#!/usr/bin/env python3
"""adlerOS, the home screen: the web app in ./static plus a small JSON API.

Standard library only, so the container is a stock Python image with this
folder mounted read-only.

    POST /api/login        {"password": "..."} -> session cookie
    POST /api/logout
    GET  /api/session      {"authenticated": bool}
    GET  /api/apps         installed apps with live status
    GET  /api/icon/<app>   the app's icon, fetched once
    GET  /api/wallpaper    the chosen wallpaper (?id=... for a specific one)
    GET  /api/dock-icon/<name>  a dock icon: yours from ./icons, or the built-in
    GET  /api/widgets      the desktop widgets you chose, and what they show
    GET  /api/updates      images with a newer version, from Cup if it's installed
    GET  /api/terminal     whether the terminal is on, and its open sessions
    POST /api/terminal     {"rows", "cols", "path"?} -> a new shell (admin mode), in that folder
    GET  /api/terminal/<id>/ws  a WebSocket: what you type in, its output out (TerminalRelay)
    POST /api/terminal/<id>/close
    GET  /api/files?path=   a folder (the Files window): /desktop, /user or /root/...
    GET  /api/files/text|raw|trash|tasks  a file to edit or download, the Trash,
                           copies and moves under way
    GET  /api/files/zip?path=  a folder and all in it, as a .zip packed as it's sent
    POST /api/files/share|unshare  {"path", "token", "days"} / {"path"}: a share link
    GET  /s/<token>        a shared file, downloaded without logging in (share links)
    POST /api/files/text|mkdir|rename|delete|move|copy|restore|empty-trash
    PUT  /api/files/upload?dir=&name=  a file, streamed in
    GET  /api/frame/<app>?secure=  whether the app can open in a window (desktop mode)
    GET  /api/notifications           what happened: apps offline, jobs, warnings
    POST /api/notifications           {"read": "all"}, {"clear": true} or {"clear": [ids]}
    GET  /api/settings     everything the Settings page shows
    POST /api/settings     any of {"name", "wallpaper", "searchUrl", "dock",
                           "widgets", "order"} (order: {collection: [app ids]})
    POST /api/password     {"current": ..., "new": ...}
    POST /api/admin        {"on": true, "password": ...} or {"on": false}
    POST /api/actions      {"action": ..., "params": {...}} -> queued for the helper
    GET  /api/maintenance  how each maintenance task last went, and its schedule
    POST /api/maintenance/schedule  {"task", "schedule": {...} or null} (admin mode)
    GET  /api/jobs[/<id>]  progress of what the helper is doing
    GET  /healthz          "ok", for Docker's healthcheck

Everything under /api except login, session, wallpaper and dock-icon needs a
login.

This app never changes the machine itself. Anything beyond its own settings
(apply homelab.env, back up, update, restart, start or stop an app, import
one) is written as a request into /data/agent/queue, where the homelab helper
on the host picks it up and runs it from the fixed list in
scripts/agent/actions.json (see that folder).
"""
import base64
import uuid
import calendar
import datetime
import gzip
import hashlib
import hmac
import http.client
import ipaddress
import json
import os
import posixpath
import re
import secrets
import shutil
import socket
import ssl
import struct
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ElementTree
from concurrent.futures import ThreadPoolExecutor
from http.cookies import CookieError, SimpleCookie
from html import unescape as html_unescape
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from stat import S_ISSOCK

import ical
import musictags

STATIC = Path(__file__).resolve().parent / "static"
# The release this is (git tag v<it>); shown in Settings.
ADLEROS_VERSION = "1.0.32"
# standalone: adlerOS on any Docker host (apps from the registry and the store);
# homelab: part of a homelab built from its catalog (containers/catalog.tsv).
MODE = "standalone" if os.environ.get("ADLEROS_MODE") == "standalone" else "homelab"
HOMELAB_MODE = MODE == "homelab"
ADLEROS = Path(os.environ.get("ADLEROS_ROOT", "/adleros"))  # this repo's catalog/ and agent/
STORE = ADLEROS / "catalog" / "store"
STANDALONE_ENV = ADLEROS / "settings.env"  # adlerOS's .env, read-only (standalone)
CATALOG = Path(os.environ.get("HOMELAB_CATALOG", "/homelab/catalog.tsv"))
HOMELAB_ENV = Path(os.environ.get("HOMELAB_ENV", "/homelab/homelab.env"))
ACTION_FILES = [ADLEROS / "agent" / "actions.json"] + (
    [Path(os.environ.get("HOMELAB_ACTIONS", "/homelab/agent/actions.json"))] if HOMELAB_MODE else [])
BACKUPS = Path(os.environ.get("HOMELAB_BACKUPS", "/homelab/backup/containers"))
# Apps found, imported or installed from the store: <registry>/<app>/app.json,
# written by the helper (containers/extras in a homelab).
REGISTRY = Path(os.environ.get("ADLEROS_REGISTRY", "/homelab/extras" if HOMELAB_MODE else "/adleros/registry"))
COLLECTION_ORDER = ("core", "system", "media", "knowledge", "productivity", "life", "files")
HOST_OS_RELEASE = Path(os.environ.get("HOST_OS_RELEASE", "/host/os-release"))
DATA = Path(os.environ.get("OS_DATA", "/data"))
ICONS = DATA / "icons"
SETTINGS_FILE = DATA / "settings.json"
NOTIFICATIONS_FILE = DATA / "notifications.json"
QUEUE = DATA / "agent" / "queue"
JOBS = DATA / "agent" / "jobs"
# Your own icons for the dock's fixed items (mounted from ./icons):
# app-store.png, settings.svg... replace the built-in ones.
ICON_OVERRIDES = Path(os.environ.get("OS_ICON_DIR", "/icons"))
# adlerOS's own dock icons (./icons can replace each): All apps, and the ones
# you pin like any app.
DOCK_ICONS = ("app-drawer", "app-store", "settings", "live-usage", "files", "terminal", "notepad", "luna", "music", "podcasts", "books", "videos", "gallery", "documents", "calendar", "tasks", "contacts", "iptv", "clock", "phone", "navigate")
DOCK_MAX_PINS = 16
# The widgets you can put on the desktop, with the defaults and the limit.
WIDGET_CATALOG = STATIC / "widgets-catalog.json"
# Drop any image here (mounted from ./wallpaper) to offer it as a wallpaper.
WALLPAPER_DIR = Path(os.environ.get("OS_WALLPAPER_DIR", "/wallpaper"))
BUILTIN_WALLPAPERS = {
    "aurora": ("Aurora", STATIC / "wallpapers" / "aurora.jpg"),
    "earth-sunrise": ("Sunrise over Earth", STATIC / "wallpapers" / "earth-sunrise.jpg"),
}
DEFAULT_WALLPAPER = "aurora"
OWNER_NAME = os.environ.get("OS_NAME", "").strip()
PORT = int(os.environ.get("OS_PORT", "8686"))
# The first password. Changing it in Settings stores a hash in settings.json,
# which from then on wins over this.
PASSWORD = os.environ["OS_PASSWORD"]
SESSION_SECRET = os.environ["OS_SESSION_SECRET"].encode()

COOKIE = "homelab_session"
SESSION_SECONDS = 30 * 86400  # the longest a login lasts, in use or not
SESSION_IDLE = 15 * 60  # a login no request has come with for this long is over (an open page asks every 4 minutes)
ICON_CDN = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons"
ICON_RETRY_SECONDS = 86400  # how long a missing icon stays missing
STATUS_TTL = 10  # seconds a port check is reused
LOGIN_WINDOW, LOGIN_MAX_FAILS = 600, 5  # 5 wrong passwords per 10 minutes per client
JOB_ID = re.compile(r"[a-f0-9]{32}")
JOB_STALE_SECONDS = 4 * 3600  # an unfinished job this old no longer blocks new ones

STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
    ".webmanifest": "application/manifest+json",
    ".wasm": "application/wasm",
    ".ttf": "font/ttf",
    ".pfb": "application/octet-stream",  # pdf.js's standard fonts (Type 1)
}
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".avif")
# frame-src: your apps' own pages, in desktop mode's windows. Any web page,
# since an app may redirect elsewhere (its login, https); whether it may be
# framed is the app's call, and adlerOS asks it first (/api/frame). img-src
# https: pictures from the internet, in a note (Luna, Notepad).
PAGE_CSP = ("default-src 'self'; img-src 'self' data: https:; style-src 'self'; script-src 'self'; media-src 'self' blob:; "
            "connect-src 'self'; frame-src http: https:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
# pdf.js's worker (Luna's PDFs, on a phone): its image decoders are
# WebAssembly. Only that worker may compile it; the page itself can't.
PDF_WORKER_CSP = PAGE_CSP.replace("script-src 'self'", "script-src 'self' 'wasm-unsafe-eval'")
# Icons come from a third party: even opened directly, an SVG can't run code.
ICON_CSP = "default-src 'none'; style-src 'unsafe-inline'; sandbox"


def stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def write_private(path, text):
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    os.replace(tmp, path)


# ------------------------------------------------------------- homelab files

def read_env_file(path):
    """KEY=VALUE lines of a .env-style file, with surrounding quotes removed."""
    values = {}
    try:
        text = path.read_text()
    except OSError:
        return values
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key or key.startswith("#"):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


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


def collection_name(collection_id):
    """A collection's title, from its folder name: life -> Life, home-lab -> Home lab."""
    if collection_id == BACKGROUND:
        return "In the background"
    return "Extras" if collection_id == EXTRAS else collection_id.replace("-", " ").capitalize()


def collections(apps):
    """The collections that have apps, in catalog order, Extras last."""
    order = list(COLLECTION_ORDER)
    for app in read_catalog() if HOMELAB_MODE else []:
        if app["genre"] not in order:
            order.append(app["genre"])
    present = {a["genre"] for a in apps} - {BACKGROUND}
    ids = [c for c in order if c in present and c != EXTRAS]
    ids += sorted(c for c in present if c not in ids and c != EXTRAS)
    if EXTRAS in present:
        ids.append(EXTRAS)
    return [{"id": c, "name": collection_name(c)} for c in ids]


def placements():
    """Collections you've put apps in yourself, like moving a file between
    folders: {app id: collection}. Only where an app shows, not what it is:
    a core app stays core (admin mode to stop it) wherever you put it."""
    placed = load_settings().get("placed")
    return placed if isinstance(placed, dict) else {}


def placed(apps):
    """The apps with your placements applied; "home" is where one came from."""
    mine = placements()
    return [{**a, "genre": mine[a["id"]], "home": a["genre"]} if mine.get(a["id"]) not in (None, a["genre"]) else a
            for a in apps]


def collection_choices():
    """Every collection an app can be put in, empty ones too, Extras last."""
    ids = list(COLLECTION_ORDER)
    for app in read_catalog() if HOMELAB_MODE else []:
        if app["genre"] not in ids and app["genre"] != EXTRAS:
            ids.append(app["genre"])
    return [{"id": c, "name": collection_name(c)} for c in ids + [EXTRAS]]


def app_order():
    """Your arrangement of each collection: {collection: [app ids]}."""
    order = load_settings().get("order")
    return order if isinstance(order, dict) else {}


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


def load_actions():
    """adlerOS's actions, plus the homelab's; the first file to name one wins.
    Ones for the other kind of install are left out."""
    merged = {}
    for path in ACTION_FILES:
        try:
            actions = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        for k, v in actions.items():
            if not k.startswith("_") and isinstance(v, dict) and v.get("mode", MODE) == MODE:
                merged.setdefault(k, v)
    return merged


# ---------------------------------------------------------------- settings

_settings_lock = threading.Lock()


def load_settings():
    try:
        data = json.loads(SETTINGS_FILE.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_settings(changes):
    with _settings_lock:
        data = load_settings()
        data.update(changes)
        write_private(SETTINGS_FILE, json.dumps(data, indent=2))


ADMIN_SECONDS = 12 * 3600
_admin = {}  # a login's id -> when its admin mode turns itself off (a time.time())


def admin_until(sid):
    """When this login's admin mode turns itself off, or 0 when it's off."""
    with _auth_lock:
        until = _admin.get(sid, 0) if sid else 0
    return until if until > time.time() else 0


def admin_left(sid):
    """Seconds until this login's admin mode turns itself off (0: it's off),
    for the page: its clock needn't agree with this one."""
    return max(0, round(admin_until(sid) - time.time()))


def admin_on(sid):
    """Admin mode: restart and shut down, delete apps, stop core and network
    apps, the terminal. Each login (a browser, a device) turns it on for
    itself, with your password, and it's off again when you turn it off, when
    that login ends, or ADMIN_SECONDS later, in case you forget. Its shells
    keep running meanwhile, out of reach until it's back on. Kept in memory:
    a restart of adlerOS turns it off everywhere."""
    return admin_until(sid) > 0


def admin_switch(sid, on):
    """Turns this login's admin mode on or off. Whether any login still has
    it on (then turning it off here leaves the shells running)."""
    now = time.time()
    with _auth_lock:
        if on:
            _admin[sid] = now + ADMIN_SECONDS
        else:
            _admin.pop(sid, None)
        for k in [k for k, until in _admin.items() if until <= now]:
            del _admin[k]
        return bool(_admin)


def needs_admin(spec, params):
    """Whether an action may only run in admin mode (its "admin" in actions.json)."""
    rule = spec.get("admin")
    if rule == "core":
        app = next((a for a in installed_apps() if a["id"] == (params or {}).get("app")), None)
        return bool(app and app["genre"] == "core")
    return rule is True


def display_name():
    return (load_settings().get("name") or OWNER_NAME).strip()


def search_url():
    """Where the home screen's web search goes; {QUERY} becomes the words.
    Default: your own 4get or SearXNG if adlerOS knows one, else DuckDuckGo."""
    chosen = load_settings().get("searchUrl")
    if chosen:
        return chosen
    apps = {a["id"]: a for a in installed_apps()}
    for app_id, path in (("4get", "/web?s={QUERY}"), ("searxng", "/search?q={QUERY}")):
        if apps.get(app_id, {}).get("url"):
            return apps[app_id]["url"].rstrip("/") + path
    return "https://duckduckgo.com/?q={QUERY}"


# adlerOS's own windows you can pin like an app (and unpin): pre-pinned,
# once, after whatever you'd pinned already.
# adlerOS's own, pinned (and unpinned, moved about) like any app; in the dock
# from the start, in this order, until you take them out.
BUILTIN_PINS = ("adleros:app-store", "adleros:settings", "adleros:live-usage", "adleros:files", "adleros:terminal",
                "adleros:notepad", "adleros:luna", "adleros:music", "adleros:gallery", "adleros:documents", "adleros:calendar", "adleros:tasks",
                "adleros:podcasts", "adleros:books", "adleros:videos", "adleros:contacts", "adleros:iptv", "adleros:clock", "adleros:phone")
DOCK_FIRST = BUILTIN_PINS[:5]  # a new dock's (Notepad, Luna and Music: in All apps, for you to pin)
DOCK_SEED = 2  # 1: My Computer and the Terminal pinned; 2: the App Store, Settings and Live Usage too


def dock_pins():
    """Pinned to the dock, in order: installed apps and adlerOS's own."""
    settings = load_settings()
    pins = settings.get("dock", [])
    if not isinstance(pins, list):
        pins = []
    seeded = settings.get("dockSeeded")
    seeded = 1 if seeded is True else seeded if isinstance(seeded, int) else 0
    if seeded < DOCK_SEED:
        # The three that used to stay in the dock whatever you did join the
        # pins, after your apps; the rest as you had them.
        new = DOCK_FIRST if seeded < 1 else ("adleros:app-store", "adleros:settings", "adleros:live-usage")
        own = [p for p in BUILTIN_PINS if p in pins or p in new]
        pins = [p for p in pins if p not in BUILTIN_PINS] + own
        save_settings({"dock": pins, "dockSeeded": DOCK_SEED})
    installed = {a["id"] for a in installed_apps()}
    return [p for p in pins if p in installed or p in BUILTIN_PINS]


FOLDER_ID = re.compile(r"[a-z0-9]{1,16}")


def app_folders(installed=None):
    """Your folders on the home screen, {id: {name, collection, apps}}: apps
    that are gone left out, and a folder with none left gone too."""
    raw = load_settings().get("folders")
    if not isinstance(raw, dict):
        return {}
    ids = installed if installed is not None else {a["id"] for a in installed_apps()}
    found = {}
    for fid, f in raw.items():
        if not (isinstance(fid, str) and FOLDER_ID.fullmatch(fid) and isinstance(f, dict)):
            continue
        apps = [a for a in f.get("apps", []) if a in ids]
        if apps:
            found[fid] = {"name": str(f.get("name", "Folder"))[:30], "collection": f.get("collection"), "apps": apps}
    return found


def widget_catalog():
    try:
        catalog = json.loads(WIDGET_CATALOG.read_text())
    except (OSError, ValueError):
        return {"max": 4, "default": [], "ids": set()}
    return {"max": int(catalog.get("max", 4)), "default": catalog.get("default", []),
            "ids": {w["id"] for w in catalog.get("widgets", []) if isinstance(w, dict) and "id" in w}}


def selected_widgets():
    """Your widgets in order; the catalog's defaults until you pick your own."""
    catalog = widget_catalog()
    chosen = load_settings().get("widgets")
    if not isinstance(chosen, list):
        chosen = catalog["default"]
    return [w for w in chosen if w in catalog["ids"]][:catalog["max"]]


def widget_data():
    """Everything the widgets show, in one go: they poll it every few seconds."""
    apps = installed_apps()
    status = app_status(apps)
    offline = [a["name"] for a in apps if not status[a["id"]]]
    device = device_info()
    return {
        "system": {k: device.get(k) for k in ("cpu", "cpus", "memory", "disk", "temperature", "uptime", "load", "source", "history", "beszel")},
        "apps": {"total": len(apps), "up": len(apps) - len(offline), "offline": offline},
        "backups": backups_info(),
    }


def dock_icon_path(name):
    if name not in DOCK_ICONS:
        return None
    for suffix in (".svg", ".png", ".webp"):
        mine = ICON_OVERRIDES / f"{name}{suffix}"
        if mine.is_file():
            return mine
    return STATIC / "dock" / f"{name}.svg"


def valid_search_url(url):
    return (isinstance(url, str) and len(url) <= 500 and url.isprintable() and " " not in url
            and re.match(r"https?://[^/?#]+", url) is not None and "{QUERY}" in url)


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def password_ok(password):
    stored = load_settings().get("passwordHash")
    if stored:
        try:
            _, salt, digest = stored.split("$")
            given = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32)
        except ValueError:
            return False
        return hmac.compare_digest(given.hex(), digest)
    return hmac.compare_digest(password.encode(), PASSWORD.encode())


# ---------------------------------------------------------------- wallpaper

def install_setting(key, default=""):
    """KEY from the install's settings file (homelab.env, or adlerOS's .env)."""
    env = read_env_file(HOMELAB_ENV) if HOMELAB_MODE else read_env_file(STANDALONE_ENV) if STANDALONE_ENV.is_file() else os.environ
    return (env.get(key) or default).strip()


def wallpaper_dirs():
    """Where your wallpapers are: a folder in your storage (WALLPAPER_DIR in the
    settings file, Other/Wallpapers if it isn't set), and the wallpaper/
    folder next to adlerOS."""
    rel = install_setting("WALLPAPER_DIR", "Other/Wallpapers").strip("/")
    _, folder = locate(f"/user/{rel}")
    return [d for d in (folder, WALLPAPER_DIR) if d and d.is_dir()]


def custom_wallpapers():
    found, names = [], set()
    for folder in wallpaper_dirs():
        try:
            pics = sorted(p for p in folder.iterdir()
                          if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES and not p.name.startswith("."))
        except OSError:
            continue
        for p in pics:
            if p.name not in names:  # the same name in both: the storage folder's
                names.add(p.name)
                found.append(p)
    return found


def wallpaper_options():
    options = [{"id": k, "name": name} for k, (name, _) in BUILTIN_WALLPAPERS.items()]
    for p in custom_wallpapers():
        options.append({"id": f"mine:{p.name}", "name": re.sub(r"[-_]+", " ", p.stem)})
    return options


def wallpaper_path(wallpaper_id):
    if wallpaper_id in BUILTIN_WALLPAPERS:
        return BUILTIN_WALLPAPERS[wallpaper_id][1]
    if isinstance(wallpaper_id, str) and wallpaper_id.startswith("mine:"):
        return next((p for p in custom_wallpapers() if p.name == wallpaper_id[5:]), None)
    return None


def selected_wallpaper_id():
    chosen = load_settings().get("wallpaper")
    if wallpaper_path(chosen):
        return chosen
    # Not chosen yet: your own image if you added one, else the built-in.
    mine = custom_wallpapers()
    return f"mine:{mine[0].name}" if mine else DEFAULT_WALLPAPER


# -------------------------------------------------------------- device info

_cpu_sample = {"at": None, "when": 0.0, "value": None}
_cpu_lock = threading.Lock()


def cpu_usage():
    """Share of CPU time busy since the previous sample, from /proc/stat.
    Samples less than a second apart reuse the last answer, so Settings and
    the widgets polling together still see a real interval."""
    with _cpu_lock:
        now = time.monotonic()
        if now - _cpu_sample["when"] < 1.0:
            return _cpu_sample["value"]
        try:
            fields = [int(x) for x in Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:]]
        except (OSError, ValueError):
            return None
        idle, total = fields[3] + fields[4], sum(fields)
        previous = _cpu_sample["at"]
        _cpu_sample.update(at=(idle, total), when=now)
        if previous and total != previous[1]:
            _cpu_sample["value"] = round(100 * (1 - (idle - previous[0]) / (total - previous[1])), 1)
        return _cpu_sample["value"]


# ------------------------------------------------------------------ Beszel

# The machine's CPU, memory, storage and temperature from Beszel, when it's
# there and adlerOS has a login for it (BESZEL_EMAIL, BESZEL_PASSWORD; its
# address from BESZEL_URL, else this machine's and Beszel's port): the same
# numbers Beszel's own page shows, per minute, with the last hour of them.
# Without it, adlerOS reads them itself (device_info).
BESZEL_EVERY = 20  # seconds between asks: Beszel's agent reports once a minute
_beszel = {"token": None, "for": None, "at": 0.0, "answer": None, "lock": threading.Lock()}
GIB = 1024 ** 3


def beszel_conn():
    url = install_setting("BESZEL_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "beszel"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else ""
    return url, install_setting("BESZEL_EMAIL"), install_setting("BESZEL_PASSWORD")


def beszel_json(url, path, token=None, body=None):
    req = urllib.request.Request(f"{url}{path}", data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": token} if token else {})})
    with urllib.request.urlopen(req, timeout=6) as r:
        return json.loads(r.read())


def beszel_records(url, path, email, password):
    """GET a PocketBase list, logging in (again) when the token's missing or old."""
    if _beszel["for"] != (url, email, password):  # a new login in the settings file: use it
        _beszel.update(token=None, **{"for": (url, email, password)})
    for attempt in (0, 1):
        if not _beszel["token"]:
            auth = beszel_json(url, "/api/collections/users/auth-with-password", body={"identity": email, "password": password})
            _beszel["token"] = auth["token"]
        try:
            return beszel_json(url, path, _beszel["token"])
        except urllib.error.HTTPError as e:
            if e.code not in (401, 403) or attempt:
                raise
            _beszel["token"] = None
    return None


def beszel_system():
    """{"ok": True, cpu, memory, disk, temperature, load, uptime, history} from
    Beszel, or {"ok": False, "error": why}. Asked at most every BESZEL_EVERY s."""
    with _beszel["lock"]:
        if _beszel["answer"] and time.monotonic() - _beszel["at"] < BESZEL_EVERY:
            return _beszel["answer"]
        url, email, password = beszel_conn()
        if not url:
            answer = {"ok": False, "error": "nobeszel"}
        elif not email or not password:
            answer = {"ok": False, "error": "nologin", "url": url}
        else:
            try:
                answer = beszel_read(url, email, password)
            except urllib.error.HTTPError as e:
                answer = {"ok": False, "error": "refused" if e.code in (400, 401, 403) else f"beszel {e.code}", "url": url}
            except (OSError, ValueError, KeyError, TypeError) as e:
                answer = {"ok": False, "error": "unreachable", "why": str(e)[:160], "url": url}
        _beszel.update(answer=answer, at=time.monotonic())
        return answer


def beszel_read(url, email, password):
    systems = beszel_records(url, "/api/collections/systems/records?perPage=50", email, password)["items"]
    if not systems:
        return {"ok": False, "error": "nosystem", "url": url}
    # This machine: by its address, else its name, else the only one.
    here = {install_setting("ADLEROS_HOST"), install_setting("TS_IP"), socket.gethostname()} - {""}
    system = next((x for x in systems if x.get("host") in here or x.get("name") in here), systems[0] if len(systems) == 1 else None)
    if not system:
        return {"ok": False, "error": "nosystem", "url": url, "why": f"none of Beszel's systems is at {', '.join(sorted(here))}"}
    q = urllib.parse.urlencode({"filter": f"system='{system['id']}' && type='1m'", "sort": "-created", "perPage": 60,
                                "fields": "created,stats"})
    rows = beszel_records(url, f"/api/collections/system_stats/records?{q}", email, password)["items"]
    info = system.get("info") or {}

    def temp(st):
        ts = [v for v in (st.get("t") or {}).values() if isinstance(v, (int, float))]
        return round(max(ts), 1) if ts else None

    def mem(st):
        if isinstance(st.get("mem"), list) and len(st["mem"]) >= 2:
            return {"total": st["mem"][0], "used": st["mem"][1]}
        return {"total": round(st["m"] * GIB), "used": round(st["mu"] * GIB)} if st.get("m") else None

    last = rows[0]["stats"] if rows else {}
    out = {"ok": True, "url": url, "system": system.get("name"), "status": system.get("status"),
           "cpu": info.get("cpu", last.get("cpu")), "memory": mem(last),
           "disk": {"total": round(last["d"] * GIB), "used": round(last["du"] * GIB)} if last.get("d") else None,
           "temperature": round(info["dt"], 1) if isinstance(info.get("dt"), (int, float)) else temp(last),
           "load": (info.get("la") or last.get("la") or [None])[0], "uptime": info.get("u"),
           "at": rows[0]["created"] if rows else None}
    # Oldest first: {t (ms), cpu, memory (%), temperature}.
    out["history"] = [{"t": int(datetime.datetime.fromisoformat(r["created"].replace("Z", "+00:00")).timestamp() * 1000),
                       "cpu": r["stats"].get("cpu"), "memory": r["stats"].get("mp"), "temperature": temp(r["stats"])}
                      for r in reversed(rows) if r.get("created")]
    return out


def device_info():
    info = {"hostname": socket.gethostname(), "kernel": os.uname().release, "arch": os.uname().machine,
            "cpus": os.cpu_count()}
    info["os"] = read_env_file(HOST_OS_RELEASE).get("PRETTY_NAME")
    try:
        cpuinfo = Path("/proc/cpuinfo").read_text()
        model = re.search(r"^(?:Model|model name)\s*:\s*(.+)$", cpuinfo, re.M)
        info["model"] = model.group(1).strip() if model else None
    except OSError:
        info["model"] = None
    try:
        info["uptime"] = int(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError):
        info["uptime"] = None
    try:
        mem = dict(re.findall(r"^(\w+):\s+(\d+)", Path("/proc/meminfo").read_text(), re.M))
        total, available = int(mem["MemTotal"]) * 1024, int(mem["MemAvailable"]) * 1024
        info["memory"] = {"total": total, "used": total - available}
    except (OSError, KeyError, ValueError):
        info["memory"] = None
    try:
        info["temperature"] = round(int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000, 1)
    except (OSError, ValueError):
        info["temperature"] = None
    try:
        st = os.statvfs(DATA)  # the disk adlerOS (and so your homelab) lives on
        info["disk"] = {"total": st.f_blocks * st.f_frsize, "used": (st.f_blocks - st.f_bfree) * st.f_frsize}
    except OSError:
        info["disk"] = None
    info["cpu"] = cpu_usage()
    info["load"] = os.getloadavg()[0]
    info["source"] = "here"
    bz = beszel_system()
    if bz.get("ok"):
        for k in ("cpu", "memory", "disk", "temperature", "load", "uptime"):
            if bz.get(k) is not None:
                info[k] = bz[k]
        info.update(source="beszel", history=bz["history"], beszelAt=bz["at"])
    else:
        info["beszel"] = {k: bz.get(k) for k in ("error", "why", "url") if bz.get(k)}
    return info


def backups_info():
    """The backups in backup/containers: a homelab's (mounted), else through
    Root. A dated folder (2026-10-28/) or archive (2026-10-29.tar.zst) each."""
    where = BACKUPS if BACKUPS.exists() else PLACES["root"] / "backup" / "containers"
    if not where.exists():
        return {"readable": True, "last": None, "count": 0}
    try:
        dates = sorted({m[1] for p in where.iterdir() if (m := re.fullmatch(r"(\d{4}-\d{2}-\d{2})(?:\.tar\.zst)?", p.name))})
    except OSError:
        return {"readable": False, "last": None, "count": 0}
    return {"readable": True, "last": dates[-1] if dates else None, "count": len(dates)}


# -------------------------------------------------------------- maintenance

# Your homelab's maintenance scripts (dev/scripts/server: aa-all_in_one.sh and the
# rest), run as root by the helper through install-maint.sh's launcher.
# Their logs (backup/logs/<prefix>-YYYY-MM-DD_HHMMSS.log, read through Root)
# say how each last went: its last INFO/WARN/FATAL line.
MAINT_TASKS = {  # task: (its logs' prefix, its script)
    "all": ("all-in-one", "aa-all_in_one.sh"), "backup": ("backup", "zz-script_backup.sh"),
    "notes-backup": ("notes-backup", "zv-notes_backup.sh"),
    "system-update": ("system-update", "zx-system_updater.sh"), "system-cleanup": ("system-cleanup", "yy-system_cleanup.sh"),
    "container-update": ("container-update", "zy-script_updater.sh"), "container-cleanup": ("container-cleanup", "xz-script_cleanup.sh"),
}
def maint_logs_dir():
    return PLACES["root"] / "backup" / "logs"


def maint_scripts_dir():
    return PLACES["root"] / "dev" / "scripts" / "server"  # install-maint.sh's default too


MAINT_LOG_LIMIT = 512 * 1024


def maint_logs(prefix):
    """That task's logs, newest first (by the date in the name: the
    *-latest.log links don't survive every copy)."""
    try:
        return sorted((p for p in maint_logs_dir().iterdir() if re.fullmatch(rf"{re.escape(prefix)}-\d{{4}}-\d{{2}}-\d{{2}}_\d{{6}}\.log", p.name)),
                      key=lambda p: p.name, reverse=True)
    except OSError:
        return []


def maint_result(path):
    """ok, warnings or failed (from its last INFO/WARN/FATAL line), or
    unfinished (still running, or stopped)."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - 16384))
            tail = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return {"result": "unknown", "line": ""}
    last = next((l for l in reversed(tail) if re.search(r"\[(INFO|WARN|FATAL)\]", l)), "")
    text = re.sub(r"^\S+ \S+ \[\w+\]\s*", "", last)
    if "[FATAL]" in last:
        result = "failed"
    elif "WITH WARNINGS" in last.upper():
        result = "warnings"
    elif re.search(r"\bOK\b|finished", last):
        result = "ok"
    else:
        result = "unfinished"
    return {"result": result, "line": text[:200]}


def maint_status():
    tasks = []
    for task, (prefix, script) in MAINT_TASKS.items():
        logs = maint_logs(prefix)
        last = None
        if logs:
            st = logs[0].stat()
            last = {"file": logs[0].name, "time": int(st.st_mtime), **maint_result(logs[0])}
        tasks.append({"task": task, "script": script, "last": last, "logs": [p.name for p in logs[:20]]})
    # Your own copies' checksums: the page compares them with what's installed.
    sums = {}
    for name in [s for _, s in MAINT_TASKS.values()] + ["homelab-stacks.conf"]:
        try:
            sums[name] = hashlib.sha256((maint_scripts_dir() / name).read_bytes()).hexdigest()
        except OSError:
            pass
    settings = load_settings()
    rules, last = settings.get("maintSchedule") or {}, settings.get("maintScheduleLast") or {}
    now = datetime.datetime.now()
    for t in tasks:
        rule = rules.get(t["task"])
        if isinstance(rule, dict):
            at = maint_time(rule, now, ahead=True)
            t["schedule"] = {**rule, "next": int(at.timestamp()) if at else None, "last": last.get(t["task"])}
    return {"tasks": tasks, "scripts": sums, "logsFound": maint_logs_dir().is_dir(),
            "timezone": os.environ.get("TZ") or None}  # schedules are in the machine's time


# Schedules (Settings → Maintenance, a task's Schedule…): the task runs on its
# own, as if you'd pressed its Start, every day, week, month or year at a
# time on the machine's clock. Set in admin mode, it then runs whether admin
# mode is on or not. adlerOS looks every 30 seconds; a time it missed (it was
# restarting, or the helper was busy with another job) still runs within
# MAINT_CATCH_UP, and after that waits for the next one.
# Settings: maintSchedule {task: rule}, maintScheduleRan {task: the time it
# last ran for}, maintScheduleLast {task: how that went}.
MAINT_REPEATS = ("day", "week", "month", "year")
MAINT_CATCH_UP = 3 * 3600
MAINT_VOLUMES = ("all", "container-cleanup")  # the tasks that can delete unused volumes too
MAINT_NAMES = {"all": "Everything", "backup": "Back up", "notes-backup": "Back up the notes", "system-update": "Update the system",
               "system-cleanup": "Clean up the system", "container-update": "Update the containers",
               "container-cleanup": "Clean up the containers"}  # as Settings names them
_maint_lock = threading.Lock()


def maint_rule(task, raw):
    """A schedule as the page sent it, checked: (rule, None) or (None, why not).
    rule: {"repeat", "time": "HH:MM", "weekday": 0 (Monday) to 6, "day": 1 to
    31, "month": 1 to 12, "volumes": true}, the last four only as it needs them."""
    whole = lambda v, lo, hi: isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi
    if not isinstance(raw, dict) or raw.get("repeat") not in MAINT_REPEATS:
        return None, "repeat: day, week, month or year"
    if not isinstance(raw.get("time"), str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", raw["time"]):
        return None, "time: HH:MM, 00:00 to 23:59"
    rule = {"repeat": raw["repeat"], "time": raw["time"]}
    if rule["repeat"] == "week":
        if not whole(raw.get("weekday"), 0, 6):
            return None, "weekday: 0 (Monday) to 6 (Sunday)"
        rule["weekday"] = raw["weekday"]
    if rule["repeat"] in ("month", "year"):
        if not whole(raw.get("day"), 1, 31):
            return None, "day: 1 to 31"
        rule["day"] = raw["day"]
    if rule["repeat"] == "year":
        if not whole(raw.get("month"), 1, 12):
            return None, "month: 1 to 12"
        if rule["day"] > calendar.monthrange(2024, raw["month"])[1]:  # a leap year: 29 February is a day
            return None, "that month hasn't that many days"
        rule["month"] = raw["month"]
    if raw.get("volumes") is True:
        if task not in MAINT_VOLUMES:
            return None, "only Everything and Clean up the containers can delete volumes"
        rule["volumes"] = True
    return rule, None


def maint_on(rule, day):
    """Whether the rule runs on that date. The 31st (or the 29th, 30th) is a
    shorter month's last day; 29 February, the 28th in other years."""
    if rule["repeat"] == "day":
        return True
    if rule["repeat"] == "week":
        return day.weekday() == rule["weekday"]
    if rule["repeat"] == "year" and day.month != rule["month"]:
        return False
    return day.day == min(rule["day"], calendar.monthrange(day.year, day.month)[1])


def maint_time(rule, now, ahead):
    """The rule's next time after now (ahead), or its last at or before now,
    on the machine's clock; None if there's none within a year."""
    hour, minute = (int(x) for x in rule["time"].split(":"))
    for d in range(370):
        day = now.date() + datetime.timedelta(days=d if ahead else -d)
        if maint_on(rule, day):
            at = datetime.datetime.combine(day, datetime.time(hour, minute))
            if (at > now) if ahead else (at <= now):
                return at
    return None


def maint_schedule_tick(now=None):
    """Starts what's due, as said above; the tasks it started."""
    now = now or datetime.datetime.now()
    started = []
    with _maint_lock:
        settings = load_settings()
        rules = settings.get("maintSchedule") or {}
        ran, last = dict(settings.get("maintScheduleRan") or {}), dict(settings.get("maintScheduleLast") or {})
        actions = None
        for task, rule in rules.items():
            if task not in MAINT_TASKS or not isinstance(rule, dict):
                continue
            due = maint_time(rule, now, ahead=False)
            if not due or ran.get(task, 0) >= due.timestamp():
                continue
            if (now - due).total_seconds() > MAINT_CATCH_UP:
                ran[task] = due.timestamp()
                last[task] = {"at": int(time.time()), "due": int(due.timestamp()), "missed": True}
                after = maint_time(rule, now, ahead=True)
                notify("job-failed", f"{MAINT_NAMES[task]} didn't run at {due:%H:%M} on {due.day} {due:%b}",
                       "adlerOS wasn't running then, or another job took the helper for hours."
                       + (f" Next: {after.day} {after:%b, %H:%M}." if after else ""), "settings:maintenance")
                continue
            actions = actions or load_actions()
            name = f"maint-{task}-volumes" if rule.get("volumes") and task in MAINT_VOLUMES else f"maint-{task}"
            if name not in actions:
                continue
            job, busy = queue_action(name, {}, actions)
            if busy:
                continue  # after that one, if it ends in time
            ran[task] = due.timestamp()
            last[task] = {"at": int(time.time()), "due": int(due.timestamp()), "job": job["id"]}
            started.append(task)
        if ran != (settings.get("maintScheduleRan") or {}):
            save_settings({"maintScheduleRan": ran, "maintScheduleLast": last})
    return started


def set_maint_schedule(task, raw):
    """A task's schedule (None: none). (status, reply). From now on: a time
    already gone today isn't run for."""
    if task not in MAINT_TASKS:
        return 400, {"error": "no such task"}
    rule, error = (None, None) if raw is None else maint_rule(task, raw)
    if error:
        return 400, {"error": error}
    with _maint_lock:
        settings = load_settings()
        rules = dict(settings.get("maintSchedule") or {})
        ran = dict(settings.get("maintScheduleRan") or {})
        if rule:
            rules[task] = rule
            gone = maint_time(rule, datetime.datetime.now(), ahead=False)
            ran[task] = gone.timestamp() if gone else 0
        else:
            rules.pop(task, None)
            ran.pop(task, None)
        save_settings({"maintSchedule": rules, "maintScheduleRan": ran})
    return 200, maint_status()


def maint_scheduler():
    """maint_schedule_tick, every 30 seconds for as long as adlerOS runs."""
    while True:
        try:
            maint_schedule_tick()
        except Exception as e:  # one bad look mustn't stop every schedule for good
            print(f"maintenance schedule: {e}", flush=True)
        time.sleep(30)


# ------------------------------------------------------------------- actions

def action_summary(actions):
    """What the page needs to know about each action: no steps, no commands."""
    return {name: {"label": spec.get("label", name), "description": spec.get("description", ""),
                   "admin": spec.get("admin", False),
                   "params": {p: {k: rule.get(k) for k in ("pattern", "maxLength", "optional")}
                              for p, rule in spec.get("params", {}).items()}}
            for name, spec in actions.items()}


def validate_action(name, params, actions):
    """(clean params, None) or (None, error). The helper checks again, and more."""
    spec = actions.get(name) if isinstance(name, str) else None
    if not spec:
        return None, "unknown action"
    params = params or {}
    if not isinstance(params, dict):
        return None, "params must be an object"
    rules = spec.get("params", {})
    if set(params) - set(rules):
        return None, "unknown parameter"
    clean = {}
    for key, rule in rules.items():
        if key not in params:
            if rule.get("optional"):
                continue
            return None, f"missing {key}"
        value = params[key]
        if (not isinstance(value, str) or len(value) > rule.get("maxLength", 256)
                or not re.fullmatch(rule["pattern"], value)):
            return None, f"invalid {key}"
        clean[key] = value
    return clean, None


def read_job(job_id):
    if not JOB_ID.fullmatch(job_id):
        return None
    try:
        job = json.loads((JOBS / f"{job_id}.json").read_text())
    except (OSError, ValueError):
        return None
    return job if isinstance(job, dict) else None


def recent_jobs(limit=10):
    try:
        files = sorted(JOBS.glob("*.json"), key=lambda p: p.lstat().st_mtime, reverse=True)[:limit]
    except OSError:
        return []
    jobs = []
    for f in files:
        job = read_job(f.stem)
        if job:
            jobs.append({k: job.get(k) for k in ("id", "action", "params", "label", "status", "requested", "finished", "error")})
    return jobs


def unfinished_jobs():
    cutoff = time.time() - JOB_STALE_SECONDS
    for f in JOBS.glob("*.json") if JOBS.is_dir() else []:
        try:
            if f.lstat().st_mtime < cutoff:
                continue
        except OSError:
            continue
        job = read_job(f.stem)
        if job and job.get("status") in ("queued", "running"):
            yield job


def busy_job(actions):
    """An unfinished job, if there is one: the helper does one thing at a time.
    Quiet actions (status checks) don't count; they just wait their turn."""
    for job in unfinished_jobs():
        if not actions.get(job.get("action"), {}).get("quiet"):
            return job
    return None


_queue_lock = threading.Lock()


def queue_action(name, params, actions):
    with _queue_lock:
        if actions[name].get("quiet"):
            # The same check already waiting: share it rather than pile up.
            for job in unfinished_jobs():
                if job.get("action") == name and job.get("params", {}) == params:
                    return job, None
        else:
            busy = busy_job(actions)
            if busy:
                return None, busy
        QUEUE.mkdir(parents=True, exist_ok=True)
        JOBS.mkdir(parents=True, exist_ok=True)
        job_id = secrets.token_hex(16)
        job = {"id": job_id, "action": name, "params": params, "label": actions[name].get("label", name),
               "status": "queued", "requested": stamp(), "started": None, "finished": None, "exitCode": None,
               "error": None, "log": []}
        write_private(JOBS / f"{job_id}.json", json.dumps(job))
        request = {"id": job_id, "action": name, "params": params, "requested": job["requested"]}
        write_private(QUEUE / f"{job_id}.json", json.dumps(request))
        return job, None


# ----------------------------------------------------------------- updates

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


# ------------------------------------------------------------------ status

_status = {}
_status_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=16)


def local_address():
    """This machine, as adlerOS reaches its apps: its Tailscale address (TS_IP
    in a homelab, ADLEROS_HOST standalone), never loopback."""
    return (install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")) or socket.gethostname()


def _up(target):
    """Whether it answers: a port (a number) at this machine's address, or a
    name (an app served only over HTTPS) at port 443 there, asked for that
    name: any answer but a proxy's 5xx (its app is down) is up."""
    host = local_address()
    try:
        if isinstance(target, int):
            with socket.create_connection((host, target), timeout=0.8):
                return True
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE  # only whether it answers
        with socket.create_connection((host, 443), timeout=0.8) as raw, context.wrap_socket(raw, server_hostname=target) as tls:
            tls.settimeout(2)
            tls.sendall(f"HEAD / HTTP/1.1\r\nHost: {target}\r\nConnection: close\r\n\r\n".encode())
            status = tls.recv(64).split(b" ", 2)
            return len(status) > 1 and status[1].isdigit() and int(status[1]) < 500
    except OSError:
        return False


def app_status(apps):
    """{app id: up?}: whether each app's port answers (or its HTTPS name, for
    one bound to loopback). An imported app with no port can't be checked,
    so it counts as up."""
    up = port_status({a.get("check") or a["port"] for a in apps if a.get("check") or a["port"]})
    return {a["id"]: up[a.get("check") or a["port"]] if a.get("check") or a["port"] else True for a in apps}


# ----------------------------------------------------------- app windows

_frames = {}
_frames_lock = threading.Lock()
FRAME_TTL = 600


def frame_headers(app):
    """The headers of the app's page, as the browser will get them: from its
    address when that's a name of its own (through your reverse proxy, which
    can add headers), else at its port on this machine (no DNS needed). None
    if it doesn't answer."""
    host = urllib.parse.urlsplit(app["url"]).hostname or ""
    here = local_address()
    own_name = host not in ("127.0.0.1", "localhost", here)
    urls = [app["url"]] if own_name or not app.get("port") else []
    if app.get("port"):
        urls += [f"http://{here}:{app['port']}/", f"https://{here}:{app['port']}/"]
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # only to read its headers: its own certificate, often
    for url in urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "adlerOS"})
            with urllib.request.urlopen(request, timeout=4, context=context) as response:
                return response.headers
        except urllib.error.HTTPError as e:
            return e.headers  # a 401 or 404 page says it as well as any
        except (OSError, ValueError):
            continue
    return None


def cert_trusted(url):
    """Whether an https address has a certificate browsers accept. Not
    answering at all isn't a no: frame_headers says that."""
    try:
        request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "adlerOS"})
        with urllib.request.urlopen(request, timeout=4, context=ssl.create_default_context()):
            return True
    except urllib.error.HTTPError:
        return True  # it answered, over a trusted connection
    except urllib.error.URLError as e:
        return not isinstance(e.reason, ssl.SSLCertVerificationError)
    except (OSError, ValueError):
        return True


def frame_allowed(headers, host, secure=False):
    """Whether these headers let a page at `host` (adlerOS, on HTTPS if
    secure) show it in a frame. As browsers decide it: a CSP frame-ancestors,
    when there is one, is what counts, and X-Frame-Options beside it is
    ignored (Vaultwarden sends both, SAMEORIGIN and the
    ALLOWED_IFRAME_ANCESTORS you gave it). A scheme alone counts too: https:
    is any page on HTTPS (CryptPad's, with embedding on), http: any at all."""
    policy = " ".join(headers.get_all("Content-Security-Policy") or [])
    match = re.search(r"frame-ancestors\s+([^;]*)", policy, re.I)
    if not match:
        # DENY, SAMEORIGIN (adlerOS is another origin), ALLOW-FROM (obsolete)
        return not headers.get("X-Frame-Options", "").strip()
    name = host.split(":")[0].lower()
    for source in match[1].lower().split():
        bare = re.sub(r"^[a-z][a-z0-9+.-]*://", "", source).rstrip("/")
        if source == "*" or bare in (host.lower(), name) or (bare.startswith("*.") and name.endswith(bare[1:])):
            return True
        if source == "http:" or (source == "https:" and secure):  # http: takes HTTPS pages too (CSP 3)
            return True
    return False


# Apps whose own pages refuse to run inside another page, whatever their
# headers allow: CryptPad, with embedding on, still stops its drive, its
# office apps and its home page in a frame, so a window would only show its
# error or "Loading…" for good. Unless it's been patched to (the homelab's
# cryptpad/embed-patch.sh marks what it changes "adleros-embed"): then its
# headers decide, as for any app. app: (a file of its pages, the marker,
# why not). A registry entry's "window": "frame" says so by hand.
FRAME_REFUSED = {"cryptpad": ("/common/sframe-common-outer.js", "adleros-embed",
                              "its own pages refuse to run inside another page")}


def frame_patched(app, path, marker):
    """Whether the app serves that file with the marker in it: at its
    address, else at its port on this machine."""
    urls = [urllib.parse.urljoin(app["url"], path)]
    if app.get("port"):
        urls.append(f"http://{local_address()}:{app['port']}{path}")
    for url in urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "adlerOS"})
            with urllib.request.urlopen(request, timeout=6) as r:
                return marker.encode() in r.read(2 * 1024 * 1024)
        except (OSError, ValueError):
            continue
    return False


def frame_answer(app, host, secure):
    """{"frame": bool, "why": ...}: whether the app can open in a window."""
    url = app.get("url") or ""
    if not url:
        return {"frame": False, "why": "it has no web page"}
    if app.get("window") == "tab":
        return {"frame": False, "why": "it works best in a tab of its own"}
    refusal = FRAME_REFUSED.get(app.get("known") or app["id"])
    if app.get("window") == "https" and not secure:
        return {"frame": False, "why": "in a window it needs adlerOS on HTTPS too"}
    if secure and url.startswith("http:"):
        return {"frame": False, "why": "its page is plain HTTP and adlerOS is on HTTPS"}
    key = (app["id"], url, host)
    with _frames_lock:
        cached = _frames.get(key)
    if cached and time.monotonic() - cached[0] < FRAME_TTL:
        return cached[1]
    headers = frame_headers(app)
    if headers is None:
        answer = {"frame": False, "why": "it didn't answer adlerOS's check"}
    elif refusal and app.get("window") != "frame" and not frame_patched(app, refusal[0], refusal[1]):
        answer = {"frame": False, "why": refusal[2]}
    elif url.startswith("https:") and not cert_trusted(url):
        # A browser shows nothing at all in a frame whose certificate it
        # doesn't trust (no warning to click through): a blank window.
        answer = {"frame": False, "why": "its certificate isn't one browsers trust (its own, made for itself)"}
    elif frame_allowed(headers, host, secure):
        answer = {"frame": True, "why": ""}
    else:
        answer = {"frame": False, "why": "it doesn't allow being shown inside another page"}
    with _frames_lock:
        _frames[key] = (time.monotonic(), answer)
    return answer


def port_status(ports):
    """{port (or HTTPS name): up?} for each, checked in parallel, cached STATUS_TTL."""
    now = time.monotonic()
    with _status_lock:
        result = {p: up for p, (at, up) in _status.items() if p in ports and now - at < STATUS_TTL}
    todo = [p for p in ports if p not in result]
    for port, up in zip(todo, _pool.map(_up, todo)):
        result[port] = up
        with _status_lock:
            _status[port] = (time.monotonic(), up)
    return result


# ---------------------------------------------------------------- sessions

# A login is a signed cookie: "<expiry>.<id>.<signature>". Its id stays the
# same while the login lasts (signed again after a password change), and
# its admin mode is kept under it.
_revoked = {}  # login id -> expiry, so logging out ends that login for good
_seen = {}  # login id -> (when a request last came with it: time.monotonic(), its expiry)
_failures = {}  # client -> [times of wrong passwords]
_auth_lock = threading.Lock()


def _sign(message):
    # Keyed on the secret *and* the current password (or its hash), so a
    # password change logs out every browser.
    material = load_settings().get("passwordHash") or PASSWORD
    key = hmac.new(SESSION_SECRET, material.encode(), hashlib.sha256).digest()
    return hmac.new(key, message.encode(), hashlib.sha256).hexdigest()


def new_session(sid=None):
    """A login cookie's value: a new login, or (sid) that one signed again."""
    now = time.time()
    with _auth_lock:  # logins that expired can't come back: forget them
        for k in [k for k, (_, exp) in _seen.items() if exp < now]:
            del _seen[k]
    message = f"{int(now) + SESSION_SECONDS}.{sid or secrets.token_urlsafe(16)}"
    return f"{message}.{_sign(message)}"


def session_id(token, touch=False):
    """The login's id if the cookie is a live login, else "". One is over
    when it expires, when it's logged out, or when no request has come with
    it for SESSION_IDLE. touch: this request counts as one. A login this
    server hasn't seen yet (it was just made, or adlerOS restarted) starts
    counting now."""
    try:
        expiry, sid, signature = token.split(".")
        expiry = int(expiry)
    except (AttributeError, ValueError):
        return ""
    if not hmac.compare_digest(signature, _sign(f"{expiry}.{sid}")) or expiry < time.time():
        return ""
    now = time.monotonic()
    with _auth_lock:
        last = _seen.get(sid)
        if sid in _revoked or (last and now - last[0] > SESSION_IDLE):
            return ""
        if touch or not last:
            _seen[sid] = (now, expiry)
    return sid


def revoke(token):
    """Logging out: that login is over for good, and its admin mode with it."""
    sid = session_id(token)
    if not sid:
        return
    now = time.time()
    with _auth_lock:
        for k in [k for k, exp in _revoked.items() if exp < now]:
            del _revoked[k]
        _revoked[sid] = int(token.split(".")[0])
        _admin.pop(sid, None)


def lockout_remaining(client):
    """Seconds until this client may try again, or 0."""
    now = time.time()
    with _auth_lock:
        recent = [t for t in _failures.get(client, []) if now - t < LOGIN_WINDOW]
        _failures[client] = recent
        if len(recent) < LOGIN_MAX_FAILS:
            return 0
        return int(LOGIN_WINDOW - (now - recent[0])) + 1


def record_failure(client):
    with _auth_lock:
        _failures.setdefault(client, []).append(time.time())


# ------------------------------------------------------------------- icons

def _fetch(url, check):
    try:
        with urllib.request.urlopen(url, timeout=6) as response:
            data = response.read(512 * 1024 + 1)
    except OSError:
        return None
    return data if len(data) <= 512 * 1024 and check(data) else None


WHITE = {"#fff", "#ffffff", "white", "rgb(255,255,255)"}


def white_only(svg):
    """Whether an SVG is drawn all in white (made for dark backgrounds)."""
    text = svg[:256 * 1024].decode("utf-8", "replace").lower()
    colors = {c.replace(" ", "") for c in re.findall(r'(?:fill|stroke|stop-color)\s*[:=]\s*"?\s*(#[0-9a-f]{3,8}|[a-z]+|rgba?\([^)]*\))', text)}
    colors -= {"none", "currentcolor", "transparent", "inherit"}
    return bool(colors) and colors <= WHITE


def legible(name, svg):
    """An icon all in white is lost on a tile's white: dashboard-icons' dark
    one (<name>-dark) instead, or else this one in near-black."""
    if not white_only(svg):
        return svg
    dark = ICONS / f"{name}-dark.svg"
    missing = ICONS / f"{name}-dark.missing"
    if not dark.is_file() and not (missing.exists() and time.time() - missing.stat().st_mtime < ICON_RETRY_SECONDS):
        data = _fetch(f"{ICON_CDN}/svg/{name}-dark.svg", lambda d: b"<svg" in d[:1024])
        if data:
            tmp = ICONS / f".{name}-dark.svg.{secrets.token_hex(4)}"
            tmp.write_bytes(data)
            tmp.replace(dark)
        else:
            missing.touch()
    if dark.is_file():
        return dark.read_bytes()
    return re.sub(rb'((?:fill|stroke|stop-color)\s*[:=]\s*"?\s*)(#ffffff|#fff|white|rgb\(\s*255\s*,\s*255\s*,\s*255\s*\))',
                  rb"\1#1c1c1e", svg, flags=re.I)


# An app dashboard-icons has no icon for: its own, as a phone's home screen
# finds it. The biggest apple-touch-icon (or icon) its page names, else the
# usual places (/apple-touch-icon.png, /favicon.svg, /favicon.ico); fetched
# once, kept in data/icons as site-<app>.<ext>, and only if it really is a
# picture.
SITE_ICON_KINDS = [  # (extension, content type, does it look like one)
    ("png", "image/png", lambda d: d.startswith(b"\x89PNG\r\n\x1a\n")),
    ("jpg", "image/jpeg", lambda d: d.startswith(b"\xff\xd8\xff")),
    ("webp", "image/webp", lambda d: d[:4] == b"RIFF" and d[8:12] == b"WEBP"),
    ("gif", "image/gif", lambda d: d[:6] in (b"GIF87a", b"GIF89a")),
    ("ico", "image/x-icon", lambda d: d.startswith(b"\x00\x00\x01\x00")),
    ("svg", "image/svg+xml", lambda d: b"<svg" in d[:2048]),
]


class _IconLinks(HTMLParser):
    """The icons a page links to: [(how good, address)], biggest first."""

    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        rel = a.get("rel", "").lower().split()
        if tag != "link" or not a.get("href") or not ({"icon", "apple-touch-icon", "apple-touch-icon-precomposed"} & set(rel)):
            return
        sizes = [int(n) for n in re.findall(r"(\d+)x\d+", a.get("sizes", ""))]
        size = 1024 if "svg" in a.get("type", "") or a["href"].split("?")[0].endswith(".svg") else max(sizes, default=0)
        # An apple-touch-icon is made for a home screen: square, with its own background.
        self.found.append((size + (200 if "apple-touch-icon" in " ".join(rel) else 0), a["href"]))


def site_icon(app):
    url = str(app.get("url") or "")
    if not re.match(r"https?://", url):
        return None
    key = re.sub(r"[^a-z0-9-]", "-", app["id"])
    for ext, ctype, _ in SITE_ICON_KINDS:
        cached = ICONS / f"site-{key}.{ext}"
        if cached.is_file():
            return ctype, cached.read_bytes()
    missing = ICONS / f"site-{key}.missing"
    if missing.exists() and time.time() - missing.stat().st_mtime < ICON_RETRY_SECONDS:
        return None
    page = _fetch(url, lambda d: True) or b""
    links = _IconLinks()
    try:
        links.feed(page[:512 * 1024].decode("utf-8", "replace"))
    except Exception:  # a page that isn't HTML: the usual places, then
        pass
    # The usual apple-touch-icon (180px) before a small favicon the page names.
    guesses = [(200, "/apple-touch-icon.png"), (-1, "/favicon.svg"), (-1, "/favicon.ico")]
    tries = [urllib.parse.urljoin(url, href) for _, href in sorted(links.found + guesses, key=lambda t: -t[0])]
    for address in dict.fromkeys(tries):
        if not re.match(r"https?://", address):
            continue  # a data: icon, say
        data = _fetch(address, lambda d: any(look(d) for _, _, look in SITE_ICON_KINDS))
        if not data:
            continue
        ext, ctype, _ = next(k for k in SITE_ICON_KINDS if k[2](data))
        ICONS.mkdir(parents=True, exist_ok=True)
        tmp = ICONS / f".site-{key}.{ext}.{secrets.token_hex(4)}"
        tmp.write_bytes(data)
        tmp.replace(ICONS / f"site-{key}.{ext}")
        return ctype, data
    ICONS.mkdir(parents=True, exist_ok=True)
    missing.touch()
    return None


def app_icon(app_id):
    """(content type, bytes) of an app's icon, or None to use a lettered tile."""
    app = next((a for a in read_catalog() + registry_apps() + registry_apps(installed=False) + store_apps()
                if a["id"] == app_id), None)
    if not app:
        return None
    found = dashboard_icon(app["icon"][3:]) if app["icon"].startswith("di:") else None
    return found or site_icon(app)


def dashboard_icon(name):
    """(content type, bytes) of dashboard-icons' <name>, or None."""
    if not re.fullmatch(r"[a-z0-9-]+", name):
        return None
    kinds = [("svg", "image/svg+xml", lambda d: b"<svg" in d[:1024]),
             ("png", "image/png", lambda d: d.startswith(b"\x89PNG\r\n\x1a\n"))]
    for ext, ctype, _ in kinds:
        cached = ICONS / f"{name}.{ext}"
        if cached.is_file():
            return ctype, legible(name, cached.read_bytes()) if ext == "svg" else cached.read_bytes()
    missing = ICONS / f"{name}.missing"
    if missing.exists() and time.time() - missing.stat().st_mtime < ICON_RETRY_SECONDS:
        return None
    for ext, ctype, check in kinds:
        data = _fetch(f"{ICON_CDN}/{ext}/{name}.{ext}", check)
        if data:
            tmp = ICONS / f".{name}.{ext}.{secrets.token_hex(4)}"
            tmp.write_bytes(data)
            tmp.replace(ICONS / f"{name}.{ext}")
            return ctype, legible(name, data) if ext == "svg" else data
    missing.touch()
    return None


# --------------------------------------------------------------- terminal

TERM_DIR = DATA / "agent" / "term"
TERM_ID = re.compile(r"[a-f0-9]{32}")
TERM_START_WITHIN = 60  # seconds the terminal host takes a request for (its START_WITHIN)
TERM_CHUNK = 256 * 1024
TERM_HEADER = struct.Struct(">cI")  # the terminal host's messages: a type, a length (agent/terminal.py)
TERM_REPLAY = 1024 * 1024  # the last of a file session's output, for a window that connects (the host's REPLAY)
TERM_PING = 25  # seconds between pings: a proxy closes a connection that's been quiet for a minute


def terminal_enabled():
    """ADLEROS_TERMINAL=on in the settings file: set on the host, so adlerOS
    can't turn its own terminal on."""
    value = (read_env_file(HOMELAB_ENV).get("ADLEROS_TERMINAL", "") if HOMELAB_MODE
             else os.environ.get("ADLEROS_TERMINAL", ""))
    return value.strip().lower() in ("on", "yes", "true", "1")


def terminal_sessions():
    """Open shells, and requests the terminal host can still take (it refuses
    them after a minute, so one it never saw doesn't count forever)."""
    def open_(p):
        if (p / "ended").exists() or (p / "close").exists():
            return False
        if (p / "started.json").exists():
            return True
        try:
            return time.time() - (p / "start.json").stat().st_mtime < TERM_START_WITHIN
        except OSError:
            return False
    def started(p):
        try:
            return (p / "started.json").stat().st_mtime
        except OSError:
            return time.time()
    try:
        found = [p for p in TERM_DIR.iterdir() if TERM_ID.fullmatch(p.name) and open_(p)]
    except OSError:
        return []
    return [p.name for p in sorted(found, key=started, reverse=True)]  # newest first


def terminal_folder(sid):
    folder = TERM_DIR / sid
    return folder if TERM_ID.fullmatch(sid) and folder.is_dir() and not folder.is_symlink() else None


def terminal_append(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def close_terminals():
    for sid in terminal_sessions():
        terminal_append(TERM_DIR / sid / "close", b"")


def terminal_socket(folder):
    """The session's socket, once the terminal host has made it: a socket of
    ours, not a link someone planted."""
    path = folder / "sock"
    try:
        info = os.lstat(path)
    except OSError:
        return None
    return path if S_ISSOCK(info.st_mode) and info.st_uid == os.getuid() else None


def terminal_ended(folder):
    try:
        return json.loads((folder / "ended").read_text())
    except (OSError, ValueError):
        return {"why": "ended"}


class WebSocket:
    """A WebSocket (RFC 6455) on a request's connection, once its handshake
    is done: whole messages in (receive blocks), frames out (send, from any
    thread). The page's frames come masked, ours go unmasked."""

    LIMIT = 1024 * 1024  # the most one message may carry

    def __init__(self, rfile, sock):
        self.rfile, self.sock = rfile, sock
        self.lock = threading.Lock()
        self.closed = False

    @staticmethod
    def frame(opcode, data):
        n = len(data)
        size = bytes([n]) if n < 126 else bytes([126]) + n.to_bytes(2, "big") if n < 65536 else bytes([127]) + n.to_bytes(8, "big")
        return bytes([0x80 | opcode]) + size + data

    def send(self, data, opcode=None):
        """Text (a str), binary (bytes), or a control frame (opcode 9: a ping)."""
        if isinstance(data, str):
            data, opcode = data.encode(), 1
        with self.lock:
            if self.closed:
                raise ConnectionError("closed")
            self.sock.sendall(self.frame(opcode or 2, data))

    def close(self, code=1000):
        with self.lock:
            if self.closed:
                return
            self.closed = True
            try:
                self.sock.sendall(self.frame(8, code.to_bytes(2, "big")))
            except OSError:
                pass

    def read(self, n):
        data = self.rfile.read(n)
        if len(data) < n:
            raise ConnectionError("the page went")
        return data

    def receive(self):
        """The next message, (1 text or 2 binary, bytes); (8, b"") once it's closed."""
        message, kind = bytearray(), None
        while True:
            head = self.read(2)
            final, opcode, n = head[0] & 0x80, head[0] & 0x0F, head[1] & 0x7F
            if not head[1] & 0x80:
                raise ValueError("an unmasked frame")
            if n == 126:
                n = int.from_bytes(self.read(2), "big")
            elif n == 127:
                n = int.from_bytes(self.read(8), "big")
            if n > self.LIMIT or len(message) + n > self.LIMIT:
                raise ValueError("a message too big")
            mask = self.read(4)
            data = self.read(n)
            if n:  # unmasked all at once, as one big number: byte by byte is slow
                data = (int.from_bytes(data, "big") ^ int.from_bytes((mask * (n // 4 + 1))[:n], "big")).to_bytes(n, "big")
            if opcode == 8:
                self.close()
                return 8, b""
            if opcode == 9:
                with self.lock:
                    if not self.closed:
                        self.sock.sendall(self.frame(10, data))  # its pong
                continue
            if opcode == 10:
                continue
            if opcode in (1, 2):
                kind = opcode
            elif opcode != 0 or kind is None:
                raise ValueError("an unknown frame")
            message += data
            if final:
                return kind, bytes(message)


class TerminalRelay:
    """A Terminal window's one connection (its WebSocket) joined to its
    session: through the session's socket, or, for a session the terminal
    host had going before it had sockets (it runs on until its last shell
    ends), through the session's files as it used to (out, in, size).
    To the page: binary, the shell's output; text, JSON: {"waiting": true}
    until the host takes the request, {"attached": true} as the output
    starts again from the last of it (the page clears its screen first),
    {"live": true} once that's all been sent and what follows is new (the
    page doesn't answer old queries in it), {"ended": {"why", "code"}},
    {"error": "admin"} when admin mode is off.
    From the page: binary, what you type; text, {"size": [rows, cols]} or
    {"close": true}."""

    def __init__(self, ws, folder, login_id):
        self.ws, self.folder, self.login_id = ws, folder, login_id
        self.mode = None  # "socket" or "files", once the host has taken the request
        self.host = None
        self.size = None
        self.lock = threading.Lock()
        self.done = threading.Event()
        self.pinged = self.checked = time.monotonic()

    def run(self):
        page = threading.Thread(target=self.from_page, name="terminal", daemon=True)
        page.start()
        try:
            mode = self.wait_for_host()
            if mode == "socket":
                self.through_socket()
            elif mode == "files":
                self.through_files()
        except (OSError, ValueError):
            pass  # the page or the host went; the page connects again if it's still there
        finally:
            self.done.set()
            self.ws.close()
            if self.host:
                self.host.close()
            # The page's own close, a second at most; then the connection
            # goes, which also wakes from_page if the page never answers.
            page.join(1)
            try:
                self.ws.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    # ---- from the page

    def from_page(self):
        try:
            while not self.done.is_set():
                kind, data = self.ws.receive()
                if kind == 8:
                    break
                if kind == 2:
                    self.typed(data)
                else:
                    self.control(json.loads(data))
        except (OSError, ValueError):
            pass
        finally:
            self.done.set()

    def to_host(self, kind, data=b""):
        self.host.sendall(TERM_HEADER.pack(kind, len(data)) + data)

    def typed(self, data):
        with self.lock:
            if self.mode == "socket":
                self.to_host(b"i", data)
            elif self.mode == "files":
                terminal_append(self.folder / "in", data)

    def control(self, msg):
        if not isinstance(msg, dict):
            return
        size = msg.get("size")
        if isinstance(size, list) and len(size) == 2 and all(isinstance(x, int) and 0 < x < 1000 for x in size):
            with self.lock:
                self.size = size
                self.send_size()
        if msg.get("close") is True:
            with self.lock:
                if self.mode == "socket":
                    self.to_host(b"c")
                else:
                    terminal_append(self.folder / "close", b"")

    def send_size(self):
        """The window's size to the session (with self.lock held)."""
        if self.size and self.mode == "socket":
            self.to_host(b"s", f"{self.size[0]} {self.size[1]}".encode())
        elif self.size and self.mode == "files":
            write_private(self.folder / "size", f"{self.size[0]} {self.size[1]}\n")

    # ---- to the page

    def tick(self):
        """A ping now and then (a quiet connection gets dropped by a proxy);
        False once admin mode is off for this login (or it logged out)."""
        now = time.monotonic()
        if now - self.pinged > TERM_PING:
            self.pinged = now
            self.ws.send(b"", 9)
        if now - self.checked > 2:
            self.checked = now
            if not admin_on(self.login_id):
                self.ws.send(json.dumps({"error": "admin"}))
                return False
        return not self.done.is_set()

    def wait_for_host(self):
        """"socket" or "files" once the terminal host has taken the request;
        None if it never will (the page is told why)."""
        told = False
        while self.tick():
            if (self.folder / "ended").exists():
                self.ws.send(json.dumps({"ended": terminal_ended(self.folder)}))
                return None
            if (self.folder / "started.json").exists():
                # A host with sockets makes the session's before it takes the request.
                return "socket" if terminal_socket(self.folder) else "files"
            if not told:
                self.ws.send(json.dumps({"waiting": True}))
                told = True
            try:
                waited = time.time() - (self.folder / "start.json").stat().st_mtime
            except OSError:
                waited = 0  # being taken right now
            if waited > TERM_START_WITHIN:
                terminal_append(self.folder / "close", b"")
                self.ws.send(json.dumps({"ended": {"why": "the terminal host didn't answer. On the machine: systemctl status adleros-terminal.path"}}))
                return None
            time.sleep(0.1)
        return None

    def through_socket(self):
        self.host = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.host.settimeout(5)
        path = self.folder / "sock"
        if len(os.fsencode(str(path))) < 100:
            self.host.connect(str(path))
        else:  # longer than Linux takes for a socket: through its folder's descriptor (as the host binds it)
            fd = os.open(self.folder, os.O_RDONLY | os.O_DIRECTORY)
            try:
                self.host.connect(f"/proc/self/fd/{fd}/sock")
            finally:
                os.close(fd)
        self.host.settimeout(1)
        self.ws.send(json.dumps({"attached": True}))
        with self.lock:
            self.mode = "socket"
            self.send_size()
        inbox = bytearray()
        while self.tick():
            try:
                data = self.host.recv(262144)
            except TimeoutError:
                continue
            if not data:  # the host went without saying (stopped)
                self.ws.send(json.dumps({"ended": terminal_ended(self.folder) if (self.folder / "ended").exists()
                                         else {"why": "the terminal host stopped"}}))
                return
            inbox += data
            while len(inbox) >= TERM_HEADER.size:
                kind, n = TERM_HEADER.unpack_from(inbox)
                if len(inbox) < TERM_HEADER.size + n:
                    break
                body = bytes(inbox[TERM_HEADER.size:TERM_HEADER.size + n])
                del inbox[:TERM_HEADER.size + n]
                if kind in (b"r", b"o") and body:
                    self.ws.send(body)
                if kind == b"r":
                    self.ws.send(json.dumps({"live": True}))
                elif kind == b"e":
                    self.ws.send(json.dumps({"ended": json.loads(body)}))
                    return

    def through_files(self):
        out = self.folder / "out"
        offset = 0
        try:
            size = out.stat().st_size
        except OSError:
            size = 0
        if size > TERM_REPLAY:  # the last of it, from a line's start
            offset = size - TERM_REPLAY
            with open(out, "rb") as f:
                f.seek(offset)
                offset += f.read(4096).find(b"\n") + 1
        self.ws.send(json.dumps({"attached": True}))
        with self.lock:
            self.mode = "files"
            self.send_size()
        live = False  # whether what's sent from here is new, past what was there as it connected
        while self.tick():
            if not live and offset >= size:
                live = True
                self.ws.send(json.dumps({"live": True}))
            try:
                size = out.stat().st_size
            except OSError:
                size = 0
            if size > offset:
                fd = os.open(out, os.O_RDONLY | os.O_NOFOLLOW)
                try:
                    os.lseek(fd, offset, os.SEEK_SET)
                    data = os.read(fd, TERM_CHUNK)
                finally:
                    os.close(fd)
                offset += len(data)
                self.ws.send(data)
                continue
            # Ended, and nothing more came out before it did.
            if (self.folder / "ended").exists() and (not out.exists() or out.stat().st_size <= offset):
                self.ws.send(json.dumps({"ended": terminal_ended(self.folder)}))
                return
            time.sleep(0.03)


# ------------------------------------------------------------------ files

# The Files window's three places, each its own mount:
#   desktop  the Desktop folder (a homelab's mailbox/), read-write
#   user     your storage folder, read-write
#   root     the homelab's own folder, read-only. Changes there go through the
#            helper, in admin mode, and only while the machine allows
#            shell-level access (ADLEROS_TERMINAL=on, like the terminal).
# A place inside another (Root's mailbox/ and storage/) counts as itself.
PLACES = {
    "desktop": Path(os.environ.get("ADLEROS_DESKTOP_MOUNT", "/places/desktop")),
    "user": Path(os.environ.get("ADLEROS_FILES", "/storage")),
    "root": Path(os.environ.get("ADLEROS_ROOT_MOUNT", "/places/root")),
}
PLACE_LABELS = {"desktop": "Desktop", "user": "User", "root": "Root"}
WRITABLE = ("desktop", "user")
TRASH = ".trash"  # deleted files wait here, at the top of their place (Root's in User's)
FILE_REQUESTS = DATA / "agent" / "files"  # a change in Root, written out for the helper
TEXT_LIMIT = 2 * 1024 * 1024  # biggest file the editor opens
UPLOAD_LIMIT = 50 * 1024 ** 3
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".env",
                 ".sh", ".bash", ".py", ".js", ".ts", ".css", ".html", ".xml", ".csv", ".tsv", ".log", ".sql",
                 ".c", ".h", ".cpp", ".rs", ".go", ".java", ".lua", ".tex", ".typ", ".srt", ".vtt", ".service",
                 ".example", ".template", ".fish"}
KINDS = {"image": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".bmp", ".svg", ".heic"},
         "video": {".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"},
         "audio": {".mp3", ".flac", ".ogg", ".opus", ".wav", ".m4a", ".aac", ".m4b"},
         "pdf": {".pdf"}, "archive": {".zip", ".tar", ".gz", ".tgz", ".xz", ".7z", ".rar", ".zst"}}
# What may be shown in the browser rather than downloaded; never HTML or SVG.
INLINE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
                ".webp": "image/webp", ".avif": "image/avif", ".bmp": "image/bmp", ".pdf": "application/pdf",
                ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg", ".ogg": "audio/ogg",
                ".opus": "audio/ogg", ".oga": "audio/ogg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".m4b": "audio/mp4",
                ".flac": "audio/flac",
                ".txt": "text/plain; charset=utf-8"}


def place_host(place):
    """Where a place is on the host (ADLEROS_HOST_*), to see one inside another."""
    value = os.environ.get("ADLEROS_HOST_STORAGE" if place == "user" else f"ADLEROS_HOST_{place.upper()}", "")
    return os.path.normpath(value) if value.startswith("/") else ""


def place_on(place):
    # Storage needs no host path (older installs don't pass one); the others do.
    return PLACES[place].is_dir() and (place == "user" or bool(place_host(place)))


def places_on():
    return [p for p in PLACES if place_on(p)]


def nested(place):
    """[(other place, its path inside this one, as parts)], deepest first."""
    here = place_host(place)
    found = []
    for other in PLACES:
        there = place_host(other)
        if here and other != place and there.startswith(here + "/") and place_on(other):
            found.append((other, there[len(here) + 1:].split("/")))
    return sorted(found, key=lambda f: -len(f[1]))


# ------------------------------------------------------------ file search

# Search (Alt+Space) finds files by name in every place: from an index made
# in the background, again every SEARCH_EVERY seconds and soon after
# anything changes through My Computer. Hidden files and folders (and the
# Trash) are left out; a place inside another (Root's storage/) is listed
# once, as itself.
SEARCH_EVERY = 1800  # a look round takes a minute on a Raspberry Pi
SEARCH_SOON = 10  # seconds after a change
SEARCH_MAX = 500_000  # files and folders, at most
SEARCH_SKIP = {"node_modules", "__pycache__", "venv"}
_search = {"paths": [], "keys": [], "at": 0.0, "full": False}
_search_lock = threading.Lock()
_search_wake = threading.Event()


def search_key(name):
    """What a name is found by: lower case, with - _ . as spaces."""
    return re.sub(r"[-_.]+", " ", name.lower())


def index_places(each=None):
    """Every place's files and folders; each(paths, keys) after each place,
    so the first look round after a start can be searched as it goes."""
    paths, keys = [], []
    for place in places_on():
        skip = {tuple(p) for _, p in nested(place)}
        stack = [(str(PLACES[place]), ())]
        while stack and len(paths) < SEARCH_MAX:
            folder, rel = stack.pop()
            try:
                with os.scandir(folder) as found:
                    entries = list(found)
            except OSError:
                continue
            for entry in entries:
                if entry.name.startswith(".") or entry.name in SEARCH_SKIP:
                    continue
                sub = (*rel, entry.name)
                try:
                    is_dir = entry.is_dir(follow_symlinks=False)
                except OSError:
                    continue
                if is_dir and sub in skip:
                    continue
                paths.append("/" + "/".join((place, *sub)) + ("/" if is_dir else ""))  # a folder ends in /
                keys.append(search_key(entry.name))
                if is_dir:
                    stack.append((entry.path, sub))
        if each:
            each(list(paths), list(keys))
    return paths, keys


def search_indexer():
    try:  # behind everything else on the CPU: this thread only
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 15)
    except (OSError, AttributeError):
        pass
    def partly(paths, keys):  # before the first whole look: what's found so far
        with _search_lock:
            if not _search["at"]:
                _search.update(paths=paths, keys=keys)

    while True:
        try:
            paths, keys = index_places(partly)
            with _search_lock:
                _search.update(paths=paths, keys=keys, at=time.time(), full=len(paths) >= SEARCH_MAX)
        except Exception as e:  # a bad folder never stops the server
            print(f"file search: couldn't look round ({e})", file=sys.stderr, flush=True)
        if _search_wake.wait(SEARCH_EVERY):
            time.sleep(SEARCH_SOON)  # a burst of changes: one look after
        _search_wake.clear()


def search_files(q, limit=40):
    """The files and folders whose names have every word of q in them,
    best first: names that start with it, then that have it as a word."""
    words = search_key(q).split()
    if not words:
        return {"items": [], "more": 0}
    with _search_lock:
        paths, keys, at = _search["paths"], _search["keys"], _search["at"]
    longest = max(words, key=len)
    hits = [i for i, key in enumerate(keys) if longest in key]
    rest = [w for w in words if w != longest]
    hits = [i for i in hits if all(w in keys[i] for w in rest)]
    whole = " ".join(words)
    hits.sort(key=lambda i: (0 if keys[i].startswith(whole) else 1 if f" {whole}" in f" {keys[i]}" else 2,
                             len(paths[i])))
    items = []
    for i in hits[:limit]:
        path = paths[i]
        is_dir = path.endswith("/")
        path = path.rstrip("/")
        items.append({"path": path, "name": path.rsplit("/", 1)[-1], "dir": is_dir,
                      "kind": file_kind(Path(path), is_dir)})
    return {"items": items, "more": max(0, len(hits) - limit), "ready": at > 0}


# ---------------------------------------------------------------- notes

# Luna's vaults: folders of notes, Obsidian's way, so a vault Obsidian
# keeps works here and back (its .obsidian settings are read, never
# written). The first is NOTES_DIR in your storage (a homelab's Notes, by
# default); you add more from Luna.
VAULT_MAX = 20000  # files listed in one vault
NOTE_MAX = 2 * 1024 * 1024
OBSIDIAN_FILES = ("app.json", "appearance.json", "graph.json", "daily-notes.json", "templates.json", "bookmarks.json")
_notes_cache = {}  # real path -> (mtime, size, facts, text)
_notes_lock = threading.Lock()
LINK_MD = re.compile(r"(!?)\[([^\]\n]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
LINK_WIKI = re.compile(r"(!?)\[\[([^\]\n|#^]*)([#^][^\]\n|]*)?(?:\|([^\]\n]*))?\]\]")
TAG = re.compile(r"(?<![\w/#&])#([A-Za-z_][\w/-]*|[0-9]+[A-Za-z_/-][\w/-]*)")
CODE = re.compile(r"^(```|~~~).*?^\1[^\n]*$|`[^`\n]*`", re.M | re.S)


def default_vault():
    """NOTES_DIR (in your storage), if it's there: the vault that's always offered."""
    rel = install_setting("NOTES_DIR", "Notes" if HOMELAB_MODE else "").strip("/")
    if not rel:
        return None
    _, real = locate(f"/user/{rel}")
    return f"/user/{rel}" if real and real.is_dir() else None


def vault_list():
    """[vault paths]: the default first, then the ones you added that are still there."""
    found = [v for v in [default_vault()] if v]
    saved = load_settings().get("vaults")
    for v in saved if isinstance(saved, list) else []:
        if isinstance(v, str) and v not in found and (lambda r: r and r.is_dir())(locate(v)[1]):
            found.append(v)
    return found


def note_facts(real, st):
    """What a note says about itself: its links, embeds, tags, headings and
    frontmatter (as written; Luna reads it). Kept until it changes."""
    with _notes_lock:
        cached = _notes_cache.get(str(real))
    if cached and cached[0] == st.st_mtime and cached[1] == st.st_size:
        return cached[2], cached[3]
    try:
        text = real.read_bytes()[:NOTE_MAX].decode("utf-8", "replace")
    except OSError:
        return {}, ""
    front = ""
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end > 0:
            front = text[4:end][:16384]
    body = CODE.sub(" ", text)
    links = [{"to": m[3], "embed": bool(m[1])} for m in LINK_MD.finditer(body)]
    links += [{"to": m[2] + (m[3] or ""), "wiki": True, "embed": bool(m[1])} for m in LINK_WIKI.finditer(body)]
    tags = sorted({m[1] for m in TAG.finditer(re.sub(r"^#+\s.*$", "", body, flags=re.M))})
    headings = [m[2].strip() for m in re.finditer(r"^(#{1,6})\s+(.+?)\s*#*$", body, re.M)][:200]
    facts = {"links": links[:2000], "tags": tags, "headings": headings, "front": front}
    with _notes_lock:
        _notes_cache[str(real)] = (st.st_mtime, st.st_size, facts, text)
        if len(_notes_cache) > 50000:
            _notes_cache.clear()
    return facts, text


def vault_walk(top):
    """(folders, files) in a vault, as paths inside it; hidden ones (.obsidian,
    .trash) left out."""
    folders, files = [], []
    for dirpath, dirnames, filenames in os.walk(top):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        rel = os.path.relpath(dirpath, top)
        rel = "" if rel == "." else rel.replace(os.sep, "/")
        if rel:
            folders.append(rel)
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            files.append((f"{rel}/{name}" if rel else name, Path(dirpath) / name))
            if len(files) >= VAULT_MAX:
                return folders, files
    return folders, files


def vault_index(vault):
    """Everything Luna needs to know about a vault at once: its folders,
    its files (notes with their facts), its Obsidian settings."""
    place, top = locate(vault)
    if not top or not top.is_dir():
        return None
    folders, found = vault_walk(top)
    files = []
    for rel, real in found:
        try:
            st = real.stat()
        except OSError:
            continue
        entry = {"path": rel, "size": st.st_size, "mtime": st.st_mtime}
        if rel.lower().endswith(".md"):
            entry.update(note_facts(real, st)[0])
        files.append(entry)
    obsidian = {}
    for name in OBSIDIAN_FILES:
        f = top / ".obsidian" / name
        try:
            if f.is_file() and f.stat().st_size < 256 * 1024:
                obsidian[name[:-5]] = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
    writable = place in WRITABLE
    return {"vault": vault, "name": top.name, "folders": folders, "files": files, "obsidian": obsidian,
            "writable": writable, "full": len(found) >= VAULT_MAX}


def vault_search(vault, q, limit=100):
    """Notes with every word of q in them, and the lines that have them."""
    words = [w for w in q.lower().split() if w][:10]
    place, top = locate(vault)
    if not words or not top or not top.is_dir():
        return []
    hits = []
    for rel, real in vault_walk(top)[1]:
        if not rel.lower().endswith(".md"):
            continue
        try:
            st = real.stat()
        except OSError:
            continue
        text = note_facts(real, st)[1]
        low = text.lower()
        name_hit = all(w in rel.lower() for w in words)
        if not name_hit and not all(w in low for w in words):
            continue
        lines = [line.strip() for line in text.splitlines() if any(w in line.lower() for w in words)][:3]
        hits.append({"path": rel, "lines": [line[:240] for line in lines], "name": name_hit})
        if len(hits) >= limit:
            break
    hits.sort(key=lambda h: (not h["name"], h["path"]))
    return hits


def link_target(note_rel, href, wiki, names):
    """The file a link in note_rel points at (a path in the vault), and how it
    was written (relative, absolute, or by name), Obsidian's way: from the
    note's folder, then from the vault's top, then by name."""
    target = urllib.parse.unquote(href.split("#", 1)[0].split("^", 1)[0]).strip()
    if not target or re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
        return None, None
    here = posixpath.dirname(note_rel)
    tries = [] if wiki else [("relative", posixpath.normpath(posixpath.join(here, target)))]
    tries += [("absolute", posixpath.normpath(target.lstrip("/")))]
    for style, cand in tries:
        for c in (cand, f"{cand}.md"):
            if c in names:
                return c, style
    base = posixpath.basename(target).lower()
    matches = sorted((n for n in names if posixpath.basename(n).lower() in (base, f"{base}.md")), key=len)
    return (matches[0], "name") if matches else (None, None)


def link_href(note_rel, target, style, names):
    """How a link to target is written from note_rel in that style, spaces as %20."""
    if style == "relative":
        path = posixpath.relpath(target, posixpath.dirname(note_rel) or ".")
    elif style == "name" and sum(posixpath.basename(n) == posixpath.basename(target) for n in names) == 1:
        path = posixpath.basename(target)
    else:
        path = target
    return urllib.parse.quote(path, safe="/-_.~!*'&=+,;@$")  # ( ) too: a ) would end the link


def vault_rename(vault, old, new, links=True):
    """Rename (or move) a note, file or folder in a vault, and every link in
    the vault that points into it (and the moved notes' own relative links),
    as Obsidian does with Automatically update internal links. {updated: n}."""
    place, top = locate(vault)
    if not top or place not in WRITABLE:
        return {"error": "that vault can't be changed here"}
    old, new = posixpath.normpath(old.strip("/")), posixpath.normpath(new.strip("/"))
    src, dst = top / old, top / new
    if ".." in old.split("/") or ".." in new.split("/") or not old or not new or old == new:
        return {"error": "a path in the vault"}
    if not src.exists() or dst.exists() or not dst.parent.is_dir():
        return {"error": "it's gone, there's one by that name already, or its folder isn't there"}
    before = [rel for rel, _ in vault_walk(top)[1]]
    moved = lambda rel: rel == old or rel.startswith(old + "/")  # noqa: E731
    after_of = lambda rel: new + rel[len(old):] if moved(rel) else rel  # noqa: E731
    names_before, names_after = set(before), {after_of(r) for r in before}
    os.rename(src, dst)
    updated = 0
    for rel in before if links else []:
        if not rel.lower().endswith(".md"):
            continue
        now = after_of(rel)
        real = top / now
        try:
            text = real.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        def fix_md(m, rel=rel, now=now):
            target, style = link_target(rel, m[3], False, names_before)
            if not target or (not moved(target) and now == rel):
                return m[0]
            frag = m[3][len(m[3].split("#", 1)[0]):] if "#" in m[3] else ""
            href = link_href(now, after_of(target), style, names_after) + frag
            return m[0].replace(f"({m[3]}", f"({href}", 1).replace(f"(<{m[3]}>", f"(<{href}>", 1)

        def fix_wiki(m, rel=rel):
            target, _ = link_target(rel, m[2], True, names_before)
            if not target or not moved(target):
                return m[0]
            to = after_of(target)
            unique = sum(posixpath.basename(n) == posixpath.basename(to) for n in names_after) == 1
            name = posixpath.splitext(posixpath.basename(to))[0] if unique else posixpath.splitext(to)[0]
            return f"{m[1]}[[{name}{m[3] or ''}{'|' + m[4] if m[4] is not None else ''}]]"

        fixed = LINK_WIKI.sub(fix_wiki, LINK_MD.sub(fix_md, text))
        if fixed != text:
            tmp = real.with_name(f".{real.name}.{secrets.token_hex(4)}.saving")
            tmp.write_text(fixed, encoding="utf-8")
            os.chmod(tmp, real.stat().st_mode & 0o7777)
            os.replace(tmp, real)
            updated += 1
    return {"ok": True, "updated": updated, "path": new}


# ------------------------------------------------------------ radio stations

# Music's stations from the internet (Klassik Radio, a BBC one…): the ones you
# added, from a station's playlist file (.m3u, .m3u8, .pls, Kodi's .strm) or
# its address, in data/radio-stations.json. Played through here: a playlist
# address is followed to its stream, an http:// one plays on an https:// page,
# and what's on now (Icecast and Shoutcast say, in the stream) is kept, for
# the bar and the lock screen.
RADIO_FILE = DATA / "radio-stations.json"
RADIO_MAX = 300
RADIO_FILE_TYPES = (".m3u", ".m3u8", ".pls", ".strm", ".txt")
RADIO_PLAYLIST_TYPES = ("audio/x-mpegurl", "audio/mpegurl", "application/x-mpegurl", "audio/x-scpls", "application/pls+xml", "text/plain")
RADIO_HLS_TYPES = ("application/vnd.apple.mpegurl",)
_radio_lock = threading.Lock()
_radio_now = {}  # station id -> {"title", "at"}


def radio_stations():
    try:
        data = json.loads(RADIO_FILE.read_text())
    except (OSError, ValueError):
        return []
    items = data.get("stations") if isinstance(data, dict) else None
    return [x for x in items or [] if isinstance(x, dict) and x.get("id") and x.get("url")]


def radio_save(stations):
    write_private(RADIO_FILE, json.dumps({"stations": stations[:RADIO_MAX]}, indent=1))


def radio_url(url):
    """An address a station can be at (http or https, a host), or None."""
    url = (url or "").strip().split()[0] if (url or "").strip() else ""
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return None
    return url if parts.scheme in ("http", "https") and parts.hostname and len(url) <= 2000 else None


def radio_parse(text, name=""):
    """A station file's stations: [(name, url)]. An .m3u's #EXTINF titles
    them; a .pls its TitleN; otherwise (.strm, a bare address) the file's
    name does. An HLS stream's own playlist (#EXT-X-…) isn't a list of
    stations: its address is the station."""
    base = re.sub(r"[_]+", " ", Path(name).stem).strip() if name else ""
    if "#EXT-X-TARGETDURATION" in text or "#EXT-X-STREAM-INF" in text:
        raise ValueError("that's an HLS stream's own playlist, not a station's: add its web address instead")
    out = []
    if re.search(r"^\s*\[playlist\]", text, re.I | re.M) or re.search(r"^\s*File\d+\s*=", text, re.I | re.M):
        files, titles = {}, {}
        for line in text.splitlines():
            m = re.match(r"\s*(File|Title)(\d+)\s*=\s*(.*)", line, re.I)
            if m:
                (files if m.group(1).lower() == "file" else titles)[int(m.group(2))] = m.group(3).strip()
        for n in sorted(files):
            url = radio_url(files[n])
            if url:
                out.append((titles.get(n) or base, url))
        return out
    title = None
    for line in text.splitlines():
        line = line.strip().lstrip("﻿")
        if line.upper().startswith("#EXTINF"):
            title = line.split(",", 1)[1].strip() if "," in line else None
            continue
        if not line or line.startswith("#"):
            continue
        url = radio_url(line)
        if url:
            out.append((title or base, url))
        title = None
    return out


def radio_add(found):
    """New stations (name, url) after the ones there (one address only once):
    the ones added, and how many were there already."""
    with _radio_lock:
        stations = radio_stations()
        have = {x["url"] for x in stations}
        added = []
        for name, url in found:
            if url in have or len(stations) >= RADIO_MAX:
                continue
            host = urllib.parse.urlsplit(url).hostname or "A station"
            st = {"id": secrets.token_hex(6), "name": (name or host).strip()[:80] or host, "url": url, "added": int(time.time())}
            stations.append(st)
            added.append(st)
            have.add(url)
        radio_save(stations)
    return added, len(found) - len(added)


def radio_open(url, depth=0):
    """The station's stream, opened: (response, its address). A playlist
    address (.m3u, .pls) is read and its first station followed, three deep
    at most; an HLS one is said to be (the browser plays those itself)."""
    request = urllib.request.Request(url, headers={"User-Agent": "adlerOS radio", "Icy-MetaData": "1", "Accept": "*/*"})
    r = urllib.request.urlopen(request, timeout=20)
    ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    path = urllib.parse.urlsplit(r.geturl()).path.lower()
    if ctype in RADIO_HLS_TYPES or path.endswith(".m3u8") and ctype not in ("audio/mpeg", "audio/aac", "audio/aacp", "audio/ogg"):
        head = r.read(65536).decode("utf-8", "replace")
        if "#EXT-X-" in head or ctype in RADIO_HLS_TYPES:
            r.close()
            raise LookupError(r.geturl())
        r.close()
        return radio_follow(head, r.geturl(), depth)
    if ctype in RADIO_PLAYLIST_TYPES or path.endswith((".m3u", ".pls")):
        head = r.read(65536).decode("utf-8", "replace")
        r.close()
        return radio_follow(head, r.geturl(), depth)
    return r, r.geturl()


def radio_follow(text, at, depth):
    found = []
    try:
        found = radio_parse(text)
    except ValueError:
        raise LookupError(at)
    if not found or depth >= 3:
        raise OSError("the station's playlist names no stream")
    return radio_open(urllib.parse.urljoin(at, found[0][1]), depth + 1)


def radio_title(meta):
    """StreamTitle='Artist - Song'; from an ICY metadata block."""
    m = re.search(rb"StreamTitle='(.*?)';", meta, re.S)
    if not m:
        return None
    raw = m.group(1)
    for enc in ("utf-8", "latin-1"):
        try:
            return raw.decode(enc).strip()[:200]
        except UnicodeDecodeError:
            continue
    return None


# A station's logo, for Music: looked for once, in the background (the list
# of stations never waits for it), and kept in data/radio-logos/<id>.<ext>,
# served from here so a page never fetches it from anywhere else. First
# radio-browser.info's directory of stations (the entry with this stream, or
# this name), then the station's own pages (its address in the directory, the
# one its stream gives, an AzuraCast server's page for it). A picture named
# after the station beats a site's general icon, which on a broadcaster's
# site (srf.ch, wdr.de) is the broadcaster's, not this station's. Nothing
# found: Music draws one, and it's looked for again in a week (in an hour, if
# the directory couldn't be reached at all).
RADIO_LOGOS = DATA / "radio-logos"
RADIO_LOGO_MAX = 2 * 1024 * 1024
RADIO_LOGO_RETRY = 7 * 86400
RADIO_LOGO_GOOD = 120  # pixels: a logo this big will do
RADIO_LOGO_SMALL = 64  # and one smaller than this won't (a blurry favicon is worse than the drawn one)
RADIO_BROWSER = ("all.api.radio-browser.info", "de1.api.radio-browser.info", "de2.api.radio-browser.info")
RADIO_LOGO_AGENT = "Mozilla/5.0 (compatible; adlerOS station logos)"
_radio_logo = {"busy": False}
_radio_logo_lock = threading.Lock()


def _public(url):
    """Whether an address is out on the internet: not this machine, its
    network or the tailnet (a directory's entry could point anywhere)."""
    try:
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return False
        found = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except (OSError, ValueError, UnicodeError):
        return False
    return bool(found) and all(ipaddress.ip_address(a[4][0].split("%")[0]).is_global for a in found)


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    """Redirects followed only to the internet, as above."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, newurl) if _public(newurl) else None


_public_web = urllib.request.build_opener(_PublicRedirects)


def _web_get(url, limit, kinds, agent=RADIO_LOGO_AGENT):
    """(bytes, final address) of something on the internet, of one of these
    content types and no bigger than limit; or None."""
    if not _public(url):
        return None
    request = urllib.request.Request(url, headers={"User-Agent": agent, "Accept": "*/*"})
    for again in (True, False):  # a second go if the network blipped (not if the site said no)
        try:
            with _public_web.open(request, timeout=10) as r:
                ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if not ctype.startswith(kinds):
                    return None
                data = r.read(limit + 1)
                return (data, r.geturl()) if len(data) <= limit else None
        except urllib.error.HTTPError:
            return None
        except (OSError, ValueError, http.client.HTTPException):
            if not again:
                return None
    return None


def image_size(data):
    """(width, height) of a PNG, JPEG, GIF, WebP, or an icon file's biggest
    picture; an SVG is as big as wanted. None if it can't tell."""
    try:
        if data.startswith(b"\x89PNG\r\n\x1a\n"):
            return struct.unpack(">II", data[16:24])
        if data[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", data[6:10])
        if data.startswith(b"\x00\x00\x01\x00"):
            count = struct.unpack("<H", data[4:6])[0]
            sizes = [(data[6 + 16 * i] or 256, data[7 + 16 * i] or 256) for i in range(min(count, 64))]
            return max(sizes) if sizes else None
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            kind = data[12:16]
            if kind == b"VP8X":
                return (int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1)
            if kind == b"VP8L":
                bits = int.from_bytes(data[21:25], "little")
                return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
            if kind == b"VP8 ":
                w, h = struct.unpack("<HH", data[26:30])
                return (w & 0x3FFF, h & 0x3FFF)
        if data.startswith(b"\xff\xd8"):
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return (w, h)
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
                    i += 2 if marker != 0xFF else 1
                    continue
                i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
        if b"<svg" in data[:2048]:
            return (1024, 1024)
    except (struct.error, IndexError, ValueError):
        pass
    return None


def _logo_words(text):
    """Words to compare names by: lower case, no accents, letters apart from
    digits (SWR3: swr, 3), and no "radio" (Radio SRF 3 is SRF 3)."""
    text = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return [w for w in re.findall(r"[a-z]+|\d+", text) if w != "radio"]


def _logo_core(name):
    """A directory entry's name without what it says of the stream: "SRF 3
    (AAC 192)", "Deutschlandfunk | DLF | MP3 128k"."""
    return re.split(r"\s+\|\s*|\s*\(", str(name or ""))[0]


def _logo_named(address, words):
    """Whether a picture's address is named after the station: Radio_SRF_3.svg,
    wdr5_logo.svg, radio-srf-1-square.svg. Its digits all, and all its words
    (but one, of three or more)."""
    want = set(words)
    if not want:
        return False
    # Not the hash a site's build gives its files (srf-favicon-DaOBCX1Y.svg: no 1 in that).
    path = urllib.parse.unquote(urllib.parse.urlsplit(address).path)
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", path)
             if not (re.search(r"\d", p) and re.search(r"[A-Za-z]", p) and (len(p) >= 8 or (p != p.lower() and p != p.upper())))]
    got = want & set(_logo_words(" ".join(parts)))
    digits = {w for w in want if w.isdigit()}
    return digits <= got and len(got) >= (len(want) if len(want) < 3 else len(want) - 1)


def _logo_stream(url):
    """A stream's address to compare by: no scheme, query, or trailing / or ;."""
    try:
        p = urllib.parse.urlsplit(url or "")
        return f"{(p.hostname or '').lower()}{':' + str(p.port) if p.port else ''}{p.path.rstrip('/;')}" if p.hostname else None
    except ValueError:
        return None


def _logo_stem(stream):
    """The stream's place without its last part (…/m/drs2 of …/m/drs2/mp3_128):
    the same station in another format. A one-part address is its own."""
    host, _, path = stream.partition("/")
    parts = path.split("/")
    return f"{host}/{'/'.join(parts[:-1] if len(parts) > 1 else parts)}"


def _logo_site(url):
    """A site, to tell sites apart by: www1.wdr.de is wdr.de."""
    host = (urllib.parse.urlsplit(url or "").hostname or "") if re.match(r"https?://", url or "") else ""
    return ".".join(host.split(".")[-2:]) if host else None


def _radio_browser(path, query):
    """radio-browser.info's answer (a list of stations), from whichever of its
    servers answers; None if none does."""
    for server in RADIO_BROWSER:
        got = _web_get(f"https://{server}/json/{path}?{urllib.parse.urlencode(query)}", 4 * 1024 * 1024,
                       ("application/json",), "adlerOS/1 (finding station logos)")
        if got:
            try:
                found = json.loads(got[0])
            except ValueError:
                continue
            return [x for x in found if isinstance(x, dict)] if isinstance(found, list) else []
    return None


class _StationPage(_IconLinks):
    """A station's page: its icons, and the picture it gives for sharing."""

    def __init__(self):
        super().__init__()
        self.shared = []

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        a = {k: (v or "") for k, v in attrs}
        kind = (a.get("property") or a.get("name") or "").lower()
        if tag == "meta" and a.get("content") and kind in ("og:image", "og:image:url", "og:image:secure_url", "twitter:image"):
            self.shared.append(a["content"])


def radio_logo_find(st):
    """A station's logo: (extension, bytes) or None; and whether the
    directory answered (if not, it's soon looked for again)."""
    words = _logo_words(_logo_core(st["name"]))
    key = "".join(words)
    telling = {w for w in words if len(w) >= 3 or len(w) >= 2 and w.isdigit()}  # enough to tell a site is the station's
    streams = {_logo_stream(st["url"])} - {None}
    pages = []
    # The stream itself: where its playlist leads (the directory may know
    # that address), and the site it names (icy-url), if it's the station's.
    try:
        r, at = radio_open(st["url"])
        site = r.headers.get("icy-url") or ""
        r.close()
        streams |= {_logo_stream(at)} - {None}
        if not site.startswith(("http://", "https://")) and "." in site:
            site = f"http://{site}"
        if re.match(r"https?://", site) and telling & set(_logo_words(site)):
            pages.append(site)
    except (LookupError, OSError, ValueError, http.client.HTTPException):
        at = None
    # An AzuraCast server's stream (…/listen/<station>/…) has a page of its own.
    m = re.match(r"(https?://[^/]+)/listen/([\w-]+)/", st["url"])
    azuracast = f"{m[1]}/public/{m[2]}" if m else None

    records, answered = [], False
    asks = [("stations/byurl", {"url": st["url"]})]
    if at and at != st["url"]:
        asks.append(("stations/byurl", {"url": at}))
    if key:
        asks.append(("stations/search", {"name": _logo_core(st["name"]), "limit": 60, "order": "votes", "reverse": "true", "hidebroken": "true"}))
    for path, query in asks:
        got = _radio_browser(path, query)
        if got is not None:
            answered = True
            records += got

    # The entries that are this station: its stream (or the same one in
    # another format, by the same name), or else its name, if every entry
    # by that name is one site's (Radio 24 is three stations, in three countries).
    stems = {_logo_stem(s) for s in streams}
    keyed = lambda x: "".join(_logo_words(_logo_core(x.get("name"))))
    users = {}  # favicon -> the names it's used for
    matched = {}
    for x in records:
        icon = str(x.get("favicon") or "")
        users.setdefault(icon, set()).add(keyed(x))
        theirs = {_logo_stream(x.get("url")), _logo_stream(x.get("url_resolved"))} - {None}
        if theirs & streams:
            how = 3
        elif {_logo_stem(s) for s in theirs} & stems and set(words) & set(_logo_words(x.get("name"))):
            how = 2
        elif keyed(x) == key and len(re.sub(r"\d", "", key)) >= 3:
            how = 1
        else:
            continue
        uuid = x.get("stationuuid") or id(x)
        matched[uuid] = max(matched.get(uuid, (0, x)), (how, x), key=lambda t: t[0])
    picked = sorted(matched.values(), key=lambda t: (-t[0], -int(t[1].get("votes") or 0)))
    sure = {_logo_site(x.get("homepage")) for how, x in picked if how > 1} - {None}
    by_name = {_logo_site(x.get("homepage")) for how, x in picked if how == 1} - {None}
    picked = [(how, x) for how, x in picked
              if how > 1 or (_logo_site(x.get("homepage")) in sure if sure else len(by_name) == 1)]

    # What to try, best first: (rank, address, square only).
    tries = []
    for how, x in picked:
        icon = str(x.get("favicon") or "")
        if not re.match(r"https?://", icon):
            continue
        host = set(_logo_words(urllib.parse.urlsplit(icon).hostname))
        if _logo_named(icon, words):
            tries.append(((5, how), icon, False))
        elif re.search(r"(favicon|icon)[^/]*$", urllib.parse.urlsplit(icon).path, re.I) and not telling & host:
            # The general icon of a site that isn't the station's (mp3islam.com, of
            # its many stations): after the station's own page has had its say.
            tries.append(((1, 1, how), icon, False))
        elif len(users.get(icon, ())) < 2:  # not one shared by other stations (the broadcaster's)
            tries.append(((3, 1, how), icon, False))
        else:
            tries.append(((0, how), icon, False))
    homes = [str(x.get("homepage") or "") for _, x in picked]
    for n, page in enumerate(dict.fromkeys([*pages, *homes[:3], *([azuracast] if azuracast else [])])):
        if not re.match(r"https?://", page):
            continue
        got = _web_get(page, 1024 * 1024, ("text/html", "application/xhtml"))
        if not got:
            continue
        html, final = got[0].decode("utf-8", "replace"), got[1]
        found = _StationPage()
        try:
            found.feed(html)
        except Exception:  # a page too broken to read: what the patterns below find
            pass
        named = re.findall(r"""["'(]([^"'()\s<>]+\.(?:svg|png|jpe?g|webp))(?:\?[^"'()\s<>]*)?["')]""", html, re.I)
        # One named a logo first (radio-srf-1-square.svg); any other (a news
        # page's pictures, all under /br24/) after the directory's.
        named = [src for src in dict.fromkeys(named) if _logo_named(src, words)]
        for src in sorted(named, key=lambda src: not re.search(r"square|quadrat|logo", src, re.I))[:6]:
            rank = (4, -n) if re.search(r"square|quadrat|logo", src, re.I) else (3, 0, -n)
            tries.append((rank, urllib.parse.urljoin(final, src), False))
        for src in found.shared:
            tries.append(((2, -n), urllib.parse.urljoin(final, src), True))
        for size, src in sorted(found.found, key=lambda t: -t[0]):
            tries.append(((1, -n, size), urllib.parse.urljoin(final, src), False))
    tries.sort(key=lambda t: t[0], reverse=True)

    best = None  # (how good, extension, bytes)
    seen = set()
    for _, address, square in tries:
        if address in seen or not re.match(r"https?://", address) or len(seen) >= 14:
            continue
        seen.add(address)
        got = _web_get(address, RADIO_LOGO_MAX, ("image/", "application/octet-stream", "binary/octet-stream"))
        kind = next((k for k in SITE_ICON_KINDS if got and k[2](got[0])), None)
        size = image_size(got[0]) if kind else None
        if not size or not size[0] or not size[1]:
            continue
        side, ratio = min(size), size[0] / size[1]
        if square and not 0.8 <= ratio <= 1.25:
            continue  # a picture for sharing a link: often a banner, and not a logo
        # A wide one (a teaser, a banner with the name on) only if nothing squarer turns up.
        squarish = 0.66 <= ratio <= 1.5
        if squarish and side >= RADIO_LOGO_GOOD:
            return (kind[0], got[0]), answered
        if side >= RADIO_LOGO_SMALL and (not best or (squarish, side) > best[0]):
            best = ((squarish, side), kind[0], got[0])
    return (best[1:] if best else None), answered


def _logo_key(sid):
    return re.sub(r"[^a-z0-9-]", "-", str(sid).lower())[:40]


def radio_logo_file(sid):
    """(path, content type) of a station's logo, or (None, None)."""
    for ext, ctype, _ in SITE_ICON_KINDS:
        path = RADIO_LOGOS / f"{_logo_key(sid)}.{ext}"
        if path.is_file():
            return path, ctype
    return None, None


def radio_logo_due(sid):
    """Whether a station's logo is still to be looked for."""
    if radio_logo_file(sid)[0]:
        return False
    try:
        return time.time() >= float((RADIO_LOGOS / f"{_logo_key(sid)}.missing").read_text())
    except (OSError, ValueError):
        return True


def radio_logo_look(st):
    """Look for one station's logo, and keep it (or that there isn't one)."""
    try:
        found, answered = radio_logo_find(st)
    except Exception as e:  # whatever went wrong, it's tried again in an hour
        print(f"station logo for {st.get('name')}: {e}", file=sys.stderr)
        found, answered = None, False
    if not any(x["id"] == st["id"] for x in radio_stations()):
        return  # removed meanwhile
    RADIO_LOGOS.mkdir(parents=True, exist_ok=True)
    key = _logo_key(st["id"])
    if found:
        ext, data = found
        tmp = RADIO_LOGOS / f".{key}.{ext}.{secrets.token_hex(4)}"
        tmp.write_bytes(data)
        tmp.replace(RADIO_LOGOS / f"{key}.{ext}")
        (RADIO_LOGOS / f"{key}.missing").unlink(missing_ok=True)
    else:
        write_private(RADIO_LOGOS / f"{key}.missing", str(int(time.time() + (RADIO_LOGO_RETRY if answered else 3600))))


def _radio_logos_look():
    done = set()
    try:
        while True:
            st = next((x for x in radio_stations() if x["id"] not in done and radio_logo_due(x["id"])), None)
            if not st:
                break
            done.add(st["id"])
            radio_logo_look(st)
    finally:
        with _radio_logo_lock:
            _radio_logo["busy"] = False


def radio_logos_soon():
    """The logos still to find, looked for one after another in the
    background. Whether that's going on."""
    with _radio_logo_lock:
        if not _radio_logo["busy"] and any(radio_logo_due(x["id"]) for x in radio_stations()):
            _radio_logo["busy"] = True
            threading.Thread(target=_radio_logos_look, daemon=True).start()
        return _radio_logo["busy"]


def radio_logo_forget(sid, logo=True):
    """A station's logo forgotten (it's gone), or only that it had none (it's
    renamed: its new name might find one)."""
    key = _logo_key(sid)
    for ext in [*(k[0] for k in SITE_ICON_KINDS if logo), "missing"]:
        (RADIO_LOGOS / f"{key}.{ext}").unlink(missing_ok=True)


def radio_listed(stations=None):
    """Stations as Music gets them: each with its logo's version, if it has one."""
    try:
        have = {p.name: p for p in RADIO_LOGOS.iterdir()}
    except OSError:
        have = {}
    out = []
    for x in radio_stations() if stations is None else stations:
        path = next((have[n] for n in (f"{_logo_key(x['id'])}.{k[0]}" for k in SITE_ICON_KINDS) if n in have), None)
        try:
            out.append({**x, "logo": int(path.stat().st_mtime)} if path else x)
        except OSError:
            out.append(x)
    return out


# ------------------------------------------------------------------ music

# Music: MUSIC_DIR in your storage (Media/Music if it isn't set). Its songs'
# tags are read once and kept (data/music.json, by each file's size and
# time), and looked over again (only what changed) when Music asks and it's
# been a minute. Playlists are its .m3u8 (.m3u) files, as spotdl and other
# players write them; plays are counted in data/music-plays.json (with the
# albums and playlists you started, for Recently Played), and
# favorites kept in data/music-favorites.json (with Navidrome: its stars).
MUSIC_SUFFIXES = {".mp3", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".m4b", ".wav"}
PLAYLIST_SUFFIXES = {".m3u8", ".m3u"}
MUSIC_CACHE = DATA / "music.json"
MUSIC_PLAYS = DATA / "music-plays.json"
MUSIC_FRESH = 300  # seconds a look round is good for
_music = {"songs": None, "playlists": [], "dir": None, "top": None, "at": 0, "scanning": False, "done": 0, "total": 0,
          "tags": None}  # tags: music.json's, kept from the last look
_music_lock = threading.Lock()
_plays_lock = threading.Lock()


def music_dir():
    """(MUSIC_DIR as adlerOS writes it, its real folder or None)."""
    rel = install_setting("MUSIC_DIR", "Media/Music").strip("/")
    place, real = locate(f"/user/{rel}")
    if not real or not real.is_dir():
        return f"/user/{rel}", None
    return place_path(place, real), real


def music_song(rel, tags, mtime, lrc):
    """A song as Music shows it: its tags, else what its name and folder say
    ("Artist - Title", as spotdl and yt-dlp name them)."""
    stem = posixpath.splitext(posixpath.basename(rel))[0]
    folder = posixpath.basename(posixpath.dirname(rel))
    title, artists = tags.get("title"), tags.get("artists") or []
    if not title or not artists:
        a, sep, t = stem.partition(" - ")
        if sep and t.strip() and a.strip():
            title = title or t.strip()
            artists = artists or [x.strip() for x in a.split(",") if x.strip()]
    song = {"id": rel, "title": title or stem, "artists": artists, "album": tags.get("album") or folder or "",
            "albumArtist": tags.get("albumArtist") or (artists[0] if artists else ""), "added": int(mtime)}
    for key in ("track", "disc", "year", "genre", "duration"):
        if tags.get(key):
            song[key] = tags[key]
    if tags.get("cover"):
        song["cover"] = True
    if lrc or tags.get("lyrics"):
        song["lyrics"] = True
    return song


def music_scan():
    try:
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 15)
    except (OSError, AttributeError):
        pass
    try:
        virtual, top = music_dir()
        songs, lists = [], []
        if top:
            cache = _music["tags"]
            if not cache:
                try:
                    cache = json.loads(MUSIC_CACHE.read_text())
                except (OSError, ValueError):
                    cache = {}
            old = cache.get("songs", {}) if isinstance(cache, dict) and cache.get("top") == str(top) else {}
            found = []
            for dirpath, dirnames, filenames in os.walk(top):
                dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != TRASH)
                names = set(filenames)
                for name in sorted(filenames):
                    suffix = os.path.splitext(name)[1].lower()
                    if name.startswith("."):
                        continue
                    if suffix in MUSIC_SUFFIXES:
                        found.append((Path(dirpath) / name, names))
                    elif suffix in PLAYLIST_SUFFIXES:
                        lists.append(Path(dirpath) / name)
            with _music_lock:
                _music.update(total=len(found), done=0)
            new = {}
            for k, (real, names) in enumerate(found):
                try:
                    st = real.stat()
                except OSError:
                    continue
                rel = real.relative_to(top).as_posix()
                hit = old.get(rel)
                if hit and hit.get("s") == st.st_size and hit.get("m") == st.st_mtime:
                    tags = hit.get("t") or {}
                else:
                    tags = musictags.read_tags(real)
                new[rel] = {"s": st.st_size, "m": st.st_mtime, "t": tags}
                stem = os.path.splitext(real.name)[0]
                songs.append(music_song(rel, tags, st.st_mtime, f"{stem}.lrc" in names or f"{stem}.LRC" in names))
                if k % 25 == 0:
                    with _music_lock:
                        _music["done"] = k
            if new != old:
                write_private(MUSIC_CACHE, json.dumps({"top": str(top), "songs": new}, separators=(",", ":")))
            with _music_lock:
                _music["tags"] = {"top": str(top), "songs": new}
        known = {s["id"] for s in songs}
        playlists = [p for p in (music_playlist(real, top, known) for real in lists) if p]
        with _music_lock:
            _music.update(songs=songs, playlists=playlists, dir=virtual, top=str(top) if top else None,
                          at=time.time(), scanning=False, done=len(songs))
    except Exception as e:  # a bad file never stops the server
        print(f"music: couldn't look round ({e})", file=sys.stderr, flush=True)
        with _music_lock:
            _music.update(scanning=False, at=time.time(), songs=_music["songs"] or [])


def music_library():
    """The songs (looked over again if it's been a while), or how far the
    first look round has got."""
    with _music_lock:
        stale = time.time() - _music["at"] > MUSIC_FRESH or _music["dir"] != music_dir()[0]
        if stale and not _music["scanning"]:
            _music["scanning"] = True
            threading.Thread(target=music_scan, name="music", daemon=True).start()
        return dict(_music)


def music_item(item):
    """(real file, id) for a song: an id in the library (its path in
    MUSIC_DIR) or a file anywhere in your places ("/user/…")."""
    if not isinstance(item, str) or not item or len(item) > 4096:
        return None, None
    if item.startswith("/"):
        place, real = locate(item)
        if not real or not real.is_file():
            return None, None
        _, top = music_dir()
        if top and real.is_relative_to(top.resolve()):
            return real, real.relative_to(top.resolve()).as_posix()
        return real, place_path(place, real)
    _, top = music_dir()
    if not top:
        return None, None
    place, real = locate(f"{music_dir()[0]}/{item}")
    return (real, item) if real and real.is_file() else (None, None)


def music_track(item):
    """A song's tags, read now: one that isn't in the library."""
    real, sid = music_item(item)
    if not real or real.suffix.lower() not in MUSIC_SUFFIXES:
        return None
    st = real.stat()
    song = music_song(sid if not sid.startswith("/") else sid.lstrip("/"), musictags.read_tags(real), st.st_mtime,
                      real.with_suffix(".lrc").exists())
    song["id"] = sid
    song["dir"] = music_dir()[0]  # Music plays it before it has the library (and its dir)
    return song


def music_playlist(real, top, known=None):
    """A .m3u8/.m3u: its name and its songs (ids; a file outside the
    library as /user/…). Lines that lead nowhere are left out (counted)."""
    try:
        text = real.read_bytes().decode("utf-8-sig" if real.suffix.lower() == ".m3u8" else "utf-8", "replace")
        st = real.stat()
    except OSError:
        return None
    host = os.environ.get("ADLEROS_HOST_STORAGE", "").rstrip("/")
    top_s = str(top.resolve()) + "/" if top else None
    here = os.path.normpath(str(real.parent))
    items, missing = [], 0
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^[a-z][a-z0-9+.-]*://", line, re.I):
            missing += 1  # a stream: not a file
            continue
        line = line.replace("\\", "/")
        if host and line.startswith(host + "/"):
            target = os.path.join(str(PLACES["user"]), line[len(host) + 1:])
        elif line.startswith("/"):
            _, found = locate(line)
            target = str(found) if found else line
        else:
            target = os.path.join(here, line)  # beside it (the usual): worked out, not looked up
        target = os.path.normpath(target)
        if top_s and target.startswith(top_s):
            sid = target[len(top_s):]
            if known is not None and sid not in known:
                missing += 1
                continue
            items.append(sid)
            continue
        try:
            found = Path(target).resolve()
        except OSError:
            missing += 1
            continue
        if top_s and str(found).startswith(top_s):
            items.append(str(found)[len(top_s):])
            continue
        place = next((p for p in PLACES if place_on(p) and found.is_relative_to(PLACES[p].resolve())), None)
        if place and found.is_file() and found.suffix.lower() in MUSIC_SUFFIXES:
            items.append(place_path(place, found))
        else:
            missing += 1
    where = real.relative_to(top).as_posix() if top and real.is_relative_to(top) else None
    place = next((p for p in PLACES if place_on(p) and real.resolve().is_relative_to(PLACES[p].resolve())), None)
    return {"id": where or (place_path(place, real.resolve()) if place else real.name), "name": real.stem,
            "path": place_path(place, real.resolve()) if place else None, "items": items, "missing": missing,
            "mtime": st.st_mtime, "writable": place in WRITABLE}


def write_playlist(real, items, songs):
    """items (ids) as an .m3u8 there: paths from its folder, as players read them."""
    _, top = music_dir()
    lines = ["#EXTM3U"]
    for item in items:
        target, sid = music_item(item)
        if not target:
            continue
        song = songs.get(sid) or {}
        who = ", ".join(song.get("artists") or [])
        lines.append(f"#EXTINF:{int(song.get('duration') or -1)},{who + ' - ' if who else ''}{song.get('title') or target.stem}")
        lines.append(os.path.relpath(target, real.parent).replace(os.sep, "/"))
    tmp = real.with_name(f".{real.name}.{secrets.token_hex(4)}.saving")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if real.exists():
        os.chmod(tmp, real.stat().st_mode & 0o7777)
    os.replace(tmp, real)


def music_plays():
    try:
        data = json.loads(MUSIC_PLAYS.read_text())
    except (OSError, ValueError):
        data = {}
    return data if isinstance(data, dict) else {}


def music_played(sid):
    """One more play: counted, and first in what you played lately."""
    with _plays_lock:
        data = music_plays()
        counts = data.get("counts") if isinstance(data.get("counts"), dict) else {}
        counts[sid] = int(counts.get(sid, 0)) + 1
        recent = [r for r in data.get("recent", []) if r != sid][:299]
        write_private(MUSIC_PLAYS, json.dumps({**data, "counts": counts, "recent": [sid, *recent],
                                               "last": {**(data.get("last") or {}), sid: int(time.time())}}))


def music_played_list(kind, key):
    """An album, a playlist or a station started: first in Recently Played,
    on every device (Music's Home, the TV, the car)."""
    with _plays_lock:
        data = music_plays()
        lists = [x for x in data.get("lists", []) if isinstance(x, dict) and (x.get("kind"), x.get("key")) != (kind, key)]
        write_private(MUSIC_PLAYS, json.dumps({**data, "lists": [{"kind": kind, "key": key, "at": int(time.time())}, *lists][:50]}))


# Navidrome (same music folder): what Music plays shows up there too, now
# playing and then played, and favorites are its stars, if NAVIDROME_USER
# and NAVIDROME_PASSWORD are set.
# It's reached at NAVIDROME_URL, else at this machine's Tailscale address
# (TS_IP, ADLEROS_HOST) and Navidrome's port.
_navidrome_ids = {}  # a song's id here (its path in MUSIC_DIR) -> Navidrome's


def navidrome():
    user, password = install_setting("NAVIDROME_USER"), install_setting("NAVIDROME_PASSWORD")
    if not user or not password:
        return None
    url = install_setting("NAVIDROME_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "navidrome"), None)
        if not host or not app or not app.get("port"):
            return None
        url = f"http://{host}:{app['port']}"
    return url, user, password


def navidrome_call(cfg, view, **params):
    url, user, password = cfg
    salt = secrets.token_hex(6)  # Subsonic's token login: the password itself never goes
    query = urllib.parse.urlencode({"u": user, "t": hashlib.md5((password + salt).encode()).hexdigest(), "s": salt,
                                    "v": "1.16.1", "c": "adlerOS", "f": "json", **params})
    with urllib.request.urlopen(f"{url}/rest/{view}?{query}", timeout=8) as r:
        reply = json.loads(r.read()).get("subsonic-response", {})
    if reply.get("status") != "ok":
        raise ValueError((reply.get("error") or {}).get("message", "it said no"))
    return reply


def navidrome_id(cfg, sid, song):
    """Navidrome's id for a song: the one with the same path, else the same
    title, artist and length."""
    if sid in _navidrome_ids:
        return _navidrome_ids[sid]
    found = navidrome_call(cfg, "search3.view", query=song["title"], songCount=60, artistCount=0, albumCount=0)
    hits = (found.get("searchResult3") or {}).get("song") or []
    norm = lambda t: str(t or "").casefold().strip()  # noqa: E731
    match = next((h for h in hits if h.get("path") == sid or str(h.get("path", "")).endswith(f"/{sid}")), None)
    if not match:
        match = next((h for h in hits if norm(h.get("title")) == norm(song["title"])
                      and any(norm(a) in norm(h.get("artist")) for a in song.get("artists") or [""])
                      and abs((h.get("duration") or 0) - (song.get("duration") or 0)) <= 3), None)
    _navidrome_ids[sid] = match["id"] if match else None
    return _navidrome_ids[sid]


def navidrome_scrobble(sid, played):
    """Now playing (played=False), or played: to Navidrome, in the background."""
    cfg = navidrome()
    if not cfg or sid.startswith("/"):
        return  # not set up, or a song from outside the library (not Navidrome's)
    song = next((x for x in _music["songs"] or [] if x["id"] == sid), None)
    if not song:
        return

    def send():
        try:
            nid = navidrome_id(cfg, sid, song)
            if nid:
                navidrome_call(cfg, "scrobble.view", id=nid, submission="true" if played else "false", time=int(time.time() * 1000))
        except (OSError, ValueError, urllib.error.URLError) as e:
            print(f"music: Navidrome didn't take {sid} ({e})", file=sys.stderr, flush=True)
    threading.Thread(target=send, name="navidrome", daemon=True).start()


def navidrome_matcher(songs):
    """match(a song as Navidrome tells it) -> the same song's id here, or
    None. Navidrome makes up a path (artist/album/track - title) unless its
    player has Report Real Path on, so: the path, if it's a real one; else
    the file's name; else the title (the album and artists deciding between
    copies); else a title one of them says more of ("… (Live)") by the same
    artist. Always about as long (3 s either way)."""
    norm = lambda t: str(t or "").casefold().strip()  # noqa: E731
    known = {s["id"]: s for s in songs}
    by_name, by_title, by_length = {}, {}, {}
    for s in songs:
        by_name.setdefault(norm(posixpath.basename(s["id"])), []).append(s)
        by_title.setdefault(norm(s["title"]), []).append(s)
        by_length.setdefault(round(s.get("duration") or 0), []).append(s)

    def close(s, h):
        return not s.get("duration") or not h.get("duration") or abs(s["duration"] - h["duration"]) <= 3

    def artists(h):
        return ({norm(a.get("name")) for a in h.get("artists") or [] if isinstance(a, dict)}
                or {norm(a) for a in re.split(r"\s*[/,;&]\s*", h.get("artist") or "") if a})

    def best(candidates, h):
        theirs = artists(h)

        def score(s):
            mine = {norm(a) for a in s["artists"]}
            return (2 * (norm(s["album"]) == norm(h.get("album"))) + len(mine & theirs) / max(1, len(mine | theirs))
                    - abs((s.get("duration") or 0) - (h.get("duration") or 0)) / 10)
        candidates = [s for s in candidates if close(s, h)]
        return max(candidates, key=score)["id"] if candidates else None

    def match(h):
        parts = str(h.get("path") or "").split("/")
        for k in range(len(parts)):
            s = known.get("/".join(parts[k:]))
            if s and close(s, h):
                return s["id"]
        found = best(by_name.get(norm(parts[-1]), []), h) or best(by_title.get(norm(h.get("title")), []), h)
        if found:
            return found
        title, theirs = norm(h.get("title")), artists(h)
        near = [s for d in range(-3, 4) for s in by_length.get(round(h.get("duration") or 0) + d, [])
                if title and norm(s["title"]) and (norm(s["title"]).startswith(title) or title.startswith(norm(s["title"])))
                and {norm(a) for a in s["artists"]} & theirs]
        return best(near, h)
    return match


def navidrome_songs(cfg):
    """Every song Navidrome has: an empty search finds them all, 500 at a time."""
    songs = []
    while True:
        page = ((navidrome_call(cfg, "search3.view", query="", songCount=500, songOffset=len(songs), artistCount=0, albumCount=0)
                 .get("searchResult3") or {}).get("song") or [])
        songs += page
        if len(page) < 500 or len(songs) >= 200_000:
            return songs


# Favorites: the songs you've hearted (data/music-favorites.json, id -> when).
# With Navidrome they're its stars, both ways: one starred in its app or on
# your phone is a favorite here, and a heart here stars it there. The file
# also keeps which ones Navidrome had starred last time ("navidrome"), so a
# change made on one side since then is told apart from one the other side
# hasn't heard of yet: a star gone from Navidrome was taken off there, one
# Navidrome never had is a heart made here while it wasn't answering.
MUSIC_FAVORITES = DATA / "music-favorites.json"
NAVIDROME_FRESH = 30  # seconds Navidrome's stars are good for (its plays: MUSIC_FRESH)
_favorites_lock = threading.Lock()
_navidrome = {"at": 0, "listed": 0, "status": None, "plays": {}, "starred": {}}  # starred: id here -> Navidrome's ids
_navidrome_lock = threading.Lock()  # one look at Navidrome at a time


def music_favorites():
    try:
        data = json.loads(MUSIC_FAVORITES.read_text())
    except (OSError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}
    songs = data.get("songs") if isinstance(data.get("songs"), dict) else {}
    seen = data.get("navidrome") if isinstance(data.get("navidrome"), list) else []
    return {"songs": {k: int(v) for k, v in songs.items() if isinstance(v, (int, float))},
            "navidrome": [s for s in seen if isinstance(s, str)]}


def save_favorites(fav):
    write_private(MUSIC_FAVORITES, json.dumps(fav, separators=(",", ":")))


def navidrome_seen(sid, starred):
    """Navidrome has that song starred now (or not): remembered for next time."""
    with _favorites_lock:
        fav = music_favorites()
        seen = set(fav["navidrome"])
        (seen.add if starred else seen.discard)(sid)
        fav["navidrome"] = sorted(seen)
        save_favorites(fav)


def music_favorite(sid, on):
    """A heart put on a song (or taken off): kept, and starred (or not) in
    Navidrome too, in the background."""
    with _favorites_lock:
        fav = music_favorites()
        if on:
            fav["songs"].setdefault(sid, int(time.time()))
        else:
            fav["songs"].pop(sid, None)
        save_favorites(fav)
    cfg = navidrome()
    song = next((x for x in _music["songs"] or [] if x["id"] == sid), None)
    if not cfg or not song:
        return

    def send():
        try:
            # Taken off: every copy Navidrome has starred, or it'd be back next time.
            nids = (None if on else _navidrome["starred"].get(sid)) or [navidrome_id(cfg, sid, song)]
            if not all(nids):
                return  # a song Navidrome doesn't have
            for nid in nids:
                navidrome_call(cfg, "star.view" if on else "unstar.view", id=nid)
            if on:
                _navidrome["starred"][sid] = nids
            else:
                _navidrome["starred"].pop(sid, None)
            navidrome_seen(sid, on)
        except (OSError, ValueError, urllib.error.URLError) as e:
            print(f"music: Navidrome didn't take the star on {sid} ({e})", file=sys.stderr, flush=True)
    threading.Thread(target=send, name="navidrome", daemon=True).start()


def navidrome_sync():
    """Navidrome's stars and plays, brought here: {configured, ok, url, error}.
    Stars put on or taken off on either side since last time go to the
    other. Plays (every song's, every few minutes) are counted as Navidrome
    counts them: its apps', your phone's, and Music's own, which go there."""
    cfg = navidrome()
    if not cfg:
        return {"configured": False}
    with _navidrome_lock:
        if _navidrome["status"] and time.time() - _navidrome["at"] < NAVIDROME_FRESH:
            return _navidrome["status"]
        songs = _music["songs"]
        try:
            if not songs:
                navidrome_call(cfg, "ping.view")  # nothing to match yet (the first look round)
            else:
                navidrome_bring(cfg, songs)
            status = {"configured": True, "ok": True, "url": cfg[0]}
        except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError) as e:
            status = {"configured": True, "ok": False, "url": cfg[0], "error": str(e)}
        _navidrome.update(at=time.time(), status=status)
        return status


def navidrome_bring(cfg, songs):
    match = navidrome_matcher(songs)
    if time.time() - _navidrome["listed"] > MUSIC_FRESH:
        ids = dict.fromkeys((s["id"] for s in songs), None)  # None: not Navidrome's, no need to look again
        plays = {}
        for h in navidrome_songs(cfg):
            sid = match(h)
            if sid:
                ids[sid] = ids[sid] or h["id"]
                plays[sid] = plays.get(sid, 0) + int(h.get("playCount") or 0)  # copies of one song: all its plays
        _navidrome_ids.clear()
        _navidrome_ids.update(ids)
        _navidrome.update(listed=time.time(), plays={k: n for k, n in plays.items() if n})
    starred, when = {}, {}
    for h in (navidrome_call(cfg, "getStarred2.view").get("starred2") or {}).get("song") or []:
        sid = match(h)
        if not sid:
            continue
        starred.setdefault(sid, []).append(h["id"])
        try:
            when[sid] = calendar.timegm(time.strptime(str(h.get("starred"))[:19], "%Y-%m-%dT%H:%M:%S"))
        except ValueError:
            when[sid] = int(time.time())
    with _favorites_lock:
        fav = music_favorites()
        mine, seen = fav["songs"], set(fav["navidrome"])
        for sid in starred.keys() - seen:  # starred there since
            mine.setdefault(sid, when[sid])
        for sid in seen - starred.keys():  # taken off there since
            mine.pop(sid, None)
        save_favorites(fav)
        star = [sid for sid in mine if sid not in starred]  # hearted here, not there yet
        unstar = [sid for sid in starred if sid not in mine]  # taken off here, not there yet
    _navidrome["starred"] = starred  # a heart meanwhile changes it too
    by_id = {s["id"]: s for s in songs}
    for sid in star:
        nid = navidrome_id(cfg, sid, by_id[sid]) if sid in by_id else None
        if nid:
            navidrome_call(cfg, "star.view", id=nid)
            starred[sid] = [nid]
    for sid in unstar:
        for nid in starred.get(sid, []):
            navidrome_call(cfg, "unstar.view", id=nid)
        starred.pop(sid, None)
    # Stopped half way (Navidrome went), the next look sorts it out: what's
    # starred there and not remembered counts as starred there.
    with _favorites_lock:
        fav = music_favorites()
        fav["navidrome"] = sorted(starred)
        save_favorites(fav)


def music_counts(plays):
    """Each song's plays: Music's own, or Navidrome's where it has more."""
    counts = dict(plays.get("counts") or {})
    for sid, n in _navidrome["plays"].items():
        if n > counts.get(sid, 0):
            counts[sid] = n
    return counts


def music_cover(real):
    """(mime, bytes): the song's own picture, else its folder's (cover.jpg…)."""
    found = musictags.read_cover(real)
    if found:
        return found
    try:
        for child in real.parent.iterdir():
            if child.stem.lower() in musictags.COVER_NAMES and child.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                return INLINE_TYPES[child.suffix.lower()], child.read_bytes()
    except OSError:
        pass
    return None


def music_lyrics(real):
    """{"text", "synced"}: the .lrc beside it, else the song's own."""
    for lrc in (real.with_suffix(".lrc"), real.with_suffix(".LRC")):
        try:
            raw = lrc.read_bytes()[:512 * 1024]
        except OSError:
            continue
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin1")
        break
    else:
        text = musictags.read_lyrics(real)
    if not text or not text.strip():
        return None
    return {"text": text, "synced": bool(re.search(r"^\s*\[\d+:\d+(?:[.:]\d+)?\]", text, re.M))}


# ---------------------------------------------------------------- gallery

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


# ----------------------------------------------------------------- books

# Books: the PDFs and EPUBs in Media/Books (BOOKS_DIR), read in a window:
# a PDF's own pages (drawn by pdf.js in the page), an EPUB's chapters
# (taken out of the book here and cleaned: only the tags a book's text
# needs, nothing that runs). A PDF's words, for reading it as text, are
# taken out by the page the first time and kept here, for every device;
# its first page as its cover too. Where you are in each book:
# data/books.json.
BOOK_SUFFIXES = (".pdf", ".epub")
BOOKS_STATE = DATA / "books.json"
BOOKS_CACHE = DATA / "books"
BOOK_TEXT_LIMIT = 24 * 1024 * 1024  # a PDF's words, as the page sends them
BOOK_COVER_LIMIT = 600 * 1024
_books_lock = threading.Lock()
_epubs = {}  # path -> (mtime, parsed)
# An EPUB's tags kept as they are (class, style and scripts gone); the rest
# lose their tag and keep their words, or go entirely.
EPUB_KEEP = {"p", "div", "span", "h1", "h2", "h3", "h4", "h5", "h6", "em", "strong", "i", "b", "u", "s", "sup", "sub", "small",
             "br", "hr", "blockquote", "ul", "ol", "li", "a", "img", "table", "thead", "tbody", "tfoot", "tr", "td", "th", "caption",
             "figure", "figcaption", "section", "article", "aside", "header", "footer", "pre", "code", "dl", "dt", "dd", "cite", "q",
             "abbr", "nav", "main", "center", "big", "tt", "var", "kbd", "mark", "del", "ins"}
EPUB_DROP = {"script", "style", "head", "title", "link", "meta", "iframe", "object", "embed", "svg", "math", "form", "input",
             "button", "select", "textarea", "audio", "video", "canvas", "noscript", "template"}
EPUB_VOID = {"br", "hr", "img"}


def books_dir():
    rel = install_setting("BOOKS_DIR", "Media/Books").strip("/")
    if not places_on():
        return f"/user/{rel}", None
    _, real = locate(f"/user/{rel}")
    return f"/user/{rel}", real if real and real.is_dir() else None


def book_path(book_id):
    """The real file of a book by its id (its path in the Books folder), or None."""
    if isinstance(book_id, str) and book_id.startswith("abs:"):
        return book_abs_file(book_id[4:])
    _, root = books_dir()
    if not root or not isinstance(book_id, str) or not book_id or len(book_id) > 600:
        return None
    parts = [p for p in book_id.split("/") if p not in ("", ".")]
    if not parts or ".." in parts or any(p.startswith(".") for p in parts):
        return None
    real = root.joinpath(*parts).resolve()
    if not real.is_relative_to(root.resolve()) or real.suffix.lower() not in BOOK_SUFFIXES or not real.is_file():
        return None
    return real


def book_key(real):
    """A name for what's kept about this file (its words, its cover)."""
    st = real.stat()
    return hashlib.sha1(f"{real}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:20]


def book_names(stem):
    """(title, author) from a file's name: "Title - Author", "Author - Title",
    calibre's "Author - Title-Publisher (2004)", "Last, First - Title"; a
    colon written "  " or "_ "; "Title - Arabic Translation" kept whole."""
    s = stem.replace("_ ", ": ").replace("_", " ")
    s = re.sub(r"(?<=\w)\s{2,}(?=\w)", ": ", s)
    s = re.sub(r"-[^-]{3,80}\(\d{4}[^)]*\)\s*$", "", s)
    s = re.sub(r"\s*\(\d{4}[^)]*\)\s*$", "", s)
    s = re.sub(r"^\([^)]{1,30}\)\s*", "", s).strip()  # a series in front: (Think Now)
    parts = [p.strip() for p in re.split(r"\s+-\s+", s) if p.strip()]
    if len(parts) < 2:
        return s, ""
    first, rest = parts[0], " - ".join(parts[1:])
    if re.search(r"(?i)\b(translation|edition|version|abridged)\b", rest):
        return f"{first} ({rest})", ""
    last_first = re.fullmatch(r"([^\W\d_][\w'’-]+),\s*([^\W\d_][\w.'’ ]{0,30})", first)
    if last_first:
        return rest, f"{last_first[2].strip()} {last_first[1]}"

    def person(x):
        words = x.split()
        if not 2 <= len(words) <= 5 or len(x) > 40 or re.search(r"\d", x):
            return False
        if re.search(r"(?i)\b(the|of|and|to|a|an|in|for|how|why|what|history|guide|manual|government|economics)\b", x):
            return False
        return all(w[0].isupper() or w.lower() in ("von", "van", "de", "der", "al", "el", "bin", "ibn", "la", "le", "du") for w in words)

    if person(first) and not person(rest):
        return rest, first
    return first, rest if person(rest) else ""


def books_state():
    try:
        data = json.loads(BOOKS_STATE.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def books_list():
    _, root = books_dir()
    if not root:
        return []
    state = books_state()
    BOOKS_CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.suffix.lower() not in BOOK_SUFFIXES or any(x.startswith(".") for x in rel.parts) or not p.is_file():
            continue
        st = p.stat()
        book_id = str(rel)
        title, author = book_names(p.stem)
        kind = p.suffix.lower()[1:]
        if kind == "epub":
            meta = epub_book(p)
            if meta:
                title, author = meta.get("title") or title, meta.get("author") or author
        key = book_key(p)
        seen = state.get(book_id) or {}
        out.append({"id": book_id, "title": title, "author": author, "kind": kind, "size": st.st_size, "added": st.st_mtime,
                    "cover": (BOOKS_CACHE / f"{key}.jpg").is_file() or (kind == "epub" and bool((epub_book(p) or {}).get("cover"))),
                    "text": (BOOKS_CACHE / f"{key}.json").is_file(), "pct": seen.get("pct") or 0, "at": seen.get("at") or 0})
    return out


def books_save_state(book_id, change):
    with _books_lock:
        data = books_state()
        data[book_id] = {**data.get(book_id, {}), **change, "at": time.time()}
        write_private(BOOKS_STATE, json.dumps(data, separators=(",", ":")))


# ------------------------------------------------- Books and Audiobookshelf
# With Podcasts' Audiobookshelf key (one key, both apps), Books is online:
# the folder's books are matched to Audiobookshelf's (the same file: its
# name and size), and where you are in them goes both ways; its ebooks that
# aren't in the folder are listed too ("abs:<item id>") and fetched into
# data/books/abs the first time they're opened. Offline (no key, or it
# isn't answering), Books is the folder alone, and what wasn't sent is sent
# when Audiobookshelf is back (data/books-abs.json).
BOOKS_ABS_DIR = BOOKS_CACHE / "abs"
BOOKS_ABS_PENDING = DATA / "books-abs.json"
BOOKS_ABS_FRESH = 60  # seconds Audiobookshelf's list is good for
BOOK_ABS_LIMIT = 400 * 1024 * 1024
_books_abs = {"at": 0, "items": None}
_books_abs_lock = threading.Lock()


def books_abs_items(fresh=False):
    """Audiobookshelf's ebooks ({item id: …}), or None when it's offline."""
    url, key = abs_conn()
    if not url or not key:
        return None
    with _books_abs_lock:
        if not fresh and time.time() - _books_abs["at"] < BOOKS_ABS_FRESH:
            return _books_abs["items"]
        items = None
        try:
            progress = {p.get("libraryItemId"): p for p in abs_json("me", timeout=8).get("mediaProgress") or []}
            items = {}
            for lib in abs_json("libraries", timeout=8).get("libraries") or []:
                if lib.get("mediaType") != "book":
                    continue
                page, only_ebooks = 0, True
                while page < 50:
                    query = {"limit": 200, "page": page}
                    if only_ebooks:
                        query["filter"] = "ebooks." + base64.b64encode(b"ebook").decode()
                    try:
                        got = abs_json(f"libraries/{lib['id']}/items", query, timeout=30)
                    except urllib.error.HTTPError:
                        if not only_ebooks:
                            raise
                        only_ebooks = False  # an Audiobookshelf without that filter: all, and look
                        continue
                    results = got.get("results") or []
                    for it in results:
                        media = it.get("media") or {}
                        ebook = media.get("ebookFile") or {}
                        meta = ebook.get("metadata") or {}
                        ext = str(meta.get("ext") or media.get("ebookFormat") or "").lower().lstrip(".")
                        if ext not in ("epub", "pdf") or not ABS_ID_RE.match(str(it.get("id") or "")):
                            continue
                        info = media.get("metadata") or {}
                        prog = progress.get(it["id"]) or {}
                        rel = str(it.get("relPath") or "").strip("/")
                        # Where the file is in its library: the item itself (a
                        # book that's one file), or its ebook in the item's folder.
                        paths = [rel] if it.get("isFile") else [f"{rel}/{meta['relPath']}".strip("/")] if meta.get("relPath") else []
                        name = meta.get("filename") or (posixpath.basename(rel) if it.get("isFile") else "")
                        size = meta.get("size") or (it.get("size") if it.get("isFile") else 0) or 0
                        items[it["id"]] = {
                            "absId": it["id"], "kind": ext, "name": name, "size": size, "paths": paths,
                            "title": info.get("title") or "", "author": info.get("authorName") or ", ".join(a.get("name", "") for a in info.get("authors") or []),
                            "added": (it.get("addedAt") or 0) / 1000, "pct": prog.get("ebookProgress") or 0,
                            "loc": prog.get("ebookLocation") or "", "absAt": (prog.get("lastUpdate") or 0) / 1000}
                    page += 1
                    if len(results) < 200 or page * 200 >= (got.get("total") or 0):
                        break
        except (OSError, ValueError, KeyError, TypeError):
            items = None
        _books_abs.update(at=time.time(), items=items)
    if items is not None:
        threading.Thread(target=books_abs_flush, daemon=True).start()
    return items


def books_abs_pending():
    try:
        data = json.loads(BOOKS_ABS_PENDING.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def books_abs_send(abs_id, pct, page=None):
    """Where you are, to Audiobookshelf; kept to send later if it's offline."""
    body = {"ebookProgress": round(max(0.0, min(1.0, float(pct))), 5)}
    if page:
        body["ebookLocation"] = str(page)  # its PDF reader's page
    try:
        abs_json(f"me/progress/{abs_id}", body=body, method="PATCH", timeout=10)
        sent = True
    except (OSError, ValueError, LookupError):
        sent = False
    with _books_lock:
        pending = books_abs_pending()
        if sent and abs_id in pending:
            del pending[abs_id]
        elif not sent:
            pending[abs_id] = {"pct": pct, "page": page}
        else:
            return
        write_private(BOOKS_ABS_PENDING, json.dumps(pending, separators=(",", ":")))


def books_abs_flush():
    for abs_id, p in list(books_abs_pending().items()):
        if ABS_ID_RE.match(abs_id) and isinstance(p, dict):
            books_abs_send(abs_id, p.get("pct") or 0, p.get("page"))


def books_abs_match(local, items):
    """Each folder book's Audiobookshelf item (the same file), and the
    Audiobookshelf ebooks that aren't in the folder."""
    by_file = {(b["name"], b["size"]): b for b in items.values() if b["name"] and b["size"]}
    by_path = {p: b for b in items.values() for p in b["paths"]}
    matched, used = {}, set()
    for book in local:
        it = by_path.get(book["id"])
        if it and it["size"] and it["size"] != book["size"]:
            it = None
        it = it or by_file.get((posixpath.basename(book["id"]), book["size"]))
        if it:
            matched[book["id"]] = it
            used.add(it["absId"])
    return matched, [it for it in items.values() if it["absId"] not in used]


def book_abs_file(abs_id):
    """An Audiobookshelf ebook's file here, fetched the first time."""
    if not ABS_ID_RE.match(abs_id or ""):
        return None
    for ext in ("epub", "pdf"):
        have = BOOKS_ABS_DIR / f"{abs_id}.{ext}"
        if have.is_file():
            return have
    it = (books_abs_items() or {}).get(abs_id)
    if not it:
        return None
    BOOKS_ABS_DIR.mkdir(parents=True, exist_ok=True)
    real = BOOKS_ABS_DIR / f"{abs_id}.{it['kind']}"
    part = real.with_suffix(".part")
    try:
        with abs_open(f"/api/items/{abs_id}/ebook", timeout=60) as r, open(part, "wb") as f:
            got = 0
            while chunk := r.read(1 << 20):
                got += len(chunk)
                if got > BOOK_ABS_LIMIT:
                    raise ValueError("too big")
                f.write(chunk)
        os.chmod(part, 0o600)
        part.replace(real)
    except (OSError, ValueError, LookupError):
        try:
            part.unlink()
        except OSError:
            pass
        return None
    return real


# ---------------------------------------------------------------- EPUBs

def epub_book(real):
    """An EPUB's title, author, cover, sections (its spine) and contents, or None."""
    try:
        mtime = real.stat().st_mtime
    except OSError:
        return None
    got = _epubs.get(str(real))
    if got and got[0] == mtime:
        return got[1]
    try:
        parsed = epub_parse(real)
    except (OSError, zipfile.BadZipFile, ElementTree.ParseError, KeyError, ValueError):
        parsed = None
    _epubs[str(real)] = (mtime, parsed)
    return parsed


def epub_xml(z, name):
    data = z.read(name)
    if len(data) > 8 * 1024 * 1024:
        raise ValueError("too big")
    return ElementTree.fromstring(data)


def epub_local(tag):
    return tag.rsplit("}", 1)[-1]


def epub_parse(real):
    with zipfile.ZipFile(real) as z:
        names = set(z.namelist())
        container = epub_xml(z, "META-INF/container.xml")
        rootfile = next(e.get("full-path") for e in container.iter() if epub_local(e.tag) == "rootfile")
        opf = epub_xml(z, rootfile)
        base = posixpath.dirname(rootfile)
        join = lambda href: posixpath.normpath(posixpath.join(base, urllib.parse.unquote(href.split("#")[0])))
        meta = {"title": "", "author": "", "cover": None, "rtl": False}
        manifest, spine, cover_id, nav, ncx = {}, [], None, None, None
        for e in opf.iter():
            tag = epub_local(e.tag)
            # Written right to left (Arabic, Hebrew, Persian, Urdu…).
            if tag == "language" and re.match(r"(?i)(ar|he|fa|ur|yi|ps|ckb)\b", (e.text or "").strip()):
                meta["rtl"] = True
            elif tag == "spine" and e.get("page-progression-direction") == "rtl":
                meta["rtl"] = True
            if tag == "title" and not meta["title"]:
                meta["title"] = (e.text or "").strip()
            elif tag == "creator" and not meta["author"]:
                meta["author"] = (e.text or "").strip()
            elif tag == "meta" and e.get("name") == "cover":
                cover_id = e.get("content")
            elif tag == "item":
                manifest[e.get("id")] = {"href": join(e.get("href") or ""), "type": e.get("media-type") or "", "props": e.get("properties") or ""}
            elif tag == "itemref" and e.get("linear") != "no":
                spine.append(e.get("idref"))
            elif tag == "spine" and e.get("toc"):
                ncx = e.get("toc")
        for item_id, item in manifest.items():
            if "cover-image" in item["props"].split():
                cover_id = item_id
            if "nav" in item["props"].split():
                nav = item["href"]
        if cover_id in manifest and manifest[cover_id]["type"].startswith("image/") and manifest[cover_id]["href"] in names:
            meta["cover"] = manifest[cover_id]["href"]
        sections = []
        for idref in spine:
            item = manifest.get(idref)
            if item and item["href"] in names and "html" in item["type"]:
                text = re.sub(r"<[^>]+>", " ", z.read(item["href"]).decode("utf-8", "replace"))
                sections.append({"href": item["href"], "chars": len(re.sub(r"\s+", " ", html_unescape(text)).strip())})
        index = {s["href"]: i for i, s in enumerate(sections)}
        toc = []

        def add(title, href):
            target = join(href)
            if target in index and title:
                anchor = urllib.parse.unquote(href.split("#", 1)[1]) if "#" in href else ""
                toc.append({"title": re.sub(r"\s+", " ", title).strip()[:200], "section": index[target], "anchor": anchor})

        if nav and nav in names:
            nav_base = posixpath.dirname(nav)
            doc = z.read(nav).decode("utf-8", "replace")
            part = re.search(r'(?is)<nav[^>]*type="toc"[^>]*>(.*?)</nav>', doc) or re.search(r"(?is)<nav[^>]*>(.*?)</nav>", doc)
            for href, title in re.findall(r'(?is)<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', part.group(1) if part else ""):
                full = posixpath.normpath(posixpath.join(nav_base, href.split("#")[0])) + ("#" + href.split("#", 1)[1] if "#" in href else "")
                add(html_unescape(re.sub(r"<[^>]+>", "", title)), posixpath.relpath(full, base) if base else full)
        if not toc and ncx in manifest and manifest[ncx]["href"] in names:
            ncx_base = posixpath.dirname(manifest[ncx]["href"])
            for point in epub_xml(z, manifest[ncx]["href"]).iter():
                if epub_local(point.tag) != "navPoint":
                    continue
                label = next((t.text for t in point.iter() if epub_local(t.tag) == "text"), "")
                src = next((c.get("src") for c in point if epub_local(c.tag) == "content"), "")
                if src:
                    full = posixpath.normpath(posixpath.join(ncx_base, src.split("#")[0])) + ("#" + src.split("#", 1)[1] if "#" in src else "")
                    add(label or "", posixpath.relpath(full, base) if base else full)
        return {**meta, "sections": sections, "toc": toc}


class EpubClean(HTMLParser):
    """A chapter's body as the reader shows it: kept tags, plain words,
    pictures from the book itself, links within the book as anchors."""

    def __init__(self, book_id, section_path, anchors):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.body, self.stack = [], 0, False, []
        self.book_id, self.dir, self.anchors = book_id, posixpath.dirname(section_path), anchors

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.body = True
            return
        if tag in EPUB_DROP:
            if tag not in EPUB_VOID:
                self.skip += 1
            return
        if self.skip or tag not in EPUB_KEEP:
            return
        a = dict(attrs)
        keep = []
        if a.get("id"):
            keep.append(f'data-anchor="{html_escape(a["id"])}"')
        if tag == "img":
            src = a.get("src") or a.get("xlink:href") or ""
            if not src or re.match(r"(?i)^[a-z]+:", src):
                return
            path = posixpath.normpath(posixpath.join(self.dir, urllib.parse.unquote(src)))
            keep.append(f'src="/api/books/res?id={urllib.parse.quote(self.book_id, safe="")}&amp;p={urllib.parse.quote(path, safe="")}"')
            keep.append(f'alt="{html_escape(a.get("alt") or "")}" loading="lazy"')
        if tag == "a":
            href = a.get("href") or ""
            if href and not re.match(r"(?i)^[a-z]+:", href):
                target = posixpath.normpath(posixpath.join(self.dir, urllib.parse.unquote(href.split("#")[0]))) if href.split("#")[0] else None
                keep.append(f'data-go="{html_escape((target or "") + ("#" + href.split("#", 1)[1] if "#" in href else ""))}"')
            elif re.match(r"(?i)^https?://", href):
                keep.append(f'data-web="{html_escape(href)}"')
        for name in ("colspan", "rowspan"):
            if a.get(name, "").isdigit():
                keep.append(f'{name}="{a[name]}"')
        if a.get("dir") in ("rtl", "ltr"):
            keep.append(f'dir="{a["dir"]}"')
        self.out.append(f"<{tag}{''.join(' ' + k for k in keep)}>")
        if tag not in EPUB_VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        if tag in EPUB_DROP:
            return  # <title/>: nothing in it to leave out
        self.handle_starttag(tag, attrs)
        if tag not in EPUB_VOID and tag in EPUB_KEEP and not self.skip and self.stack and self.stack[-1] == tag:
            self.stack.pop()
            self.out.append(f"</{tag}>")

    def handle_endtag(self, tag):
        if tag in EPUB_DROP and tag not in EPUB_VOID:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in EPUB_KEEP or tag in EPUB_VOID or tag not in self.stack:
            return
        while self.stack:
            t = self.stack.pop()
            self.out.append(f"</{t}>")
            if t == tag:
                break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html_escape(data))

    def result(self):
        return "".join(self.out) + "".join(f"</{t}>" for t in reversed(self.stack))


def html_escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def epub_section(book_id, real, n):
    book = epub_book(real)
    if not book or not 0 <= n < len(book["sections"]):
        return None
    path = book["sections"][n]["href"]
    with zipfile.ZipFile(real) as z:
        raw = z.read(path)
    if len(raw) > 16 * 1024 * 1024:
        return None
    clean = EpubClean(book_id, path, {})
    clean.feed(raw.decode("utf-8", "replace"))
    clean.close()
    return clean.result()


def epub_resource(real, path):
    """A picture in the book: (mime, bytes), or None."""
    mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp"}.get(posixpath.splitext(path)[1].lower())
    if not mime:
        return None
    try:
        with zipfile.ZipFile(real) as z:
            info = z.getinfo(path)
            if info.file_size > 20 * 1024 * 1024:
                return None
            return mime, z.read(info)
    except (KeyError, OSError, zipfile.BadZipFile):
        return None


# -------------------------------------------------------------- podcasts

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


def pods_status():
    """Where Podcasts gets your books from (abs or local), and if it isn't
    Audiobookshelf, why."""
    url, key = abs_conn()
    roots = pods_roots()
    out = {"configured": bool(url and key), "local": [{"kind": k, "path": f"/user/{rel}"} for k, rel, _ in roots],
           "keyHere": PODS_KEY_FILE.is_file()}
    if not url:
        return {**out, "source": "local", "error": "noabs"}
    out["url"] = url
    if not key:
        return {**out, "source": "local", "error": "nokey"}
    try:
        me = abs_json("me", timeout=8)
        out.update(ok=True, source="abs", user=me.get("username") or "", admin=me.get("type") in ("admin", "root"),
                   canDownload=bool((me.get("permissions") or {}).get("download", True)))
    except urllib.error.HTTPError as e:
        out.update(source="local", error="refused" if e.code in (401, 403) else f"abs {e.code}")
    except (OSError, ValueError) as e:
        out.update(source="local", error="unreachable", why=str(e)[:160])
    return out


def pods_connect(token):
    """Tries the key; kept if Audiobookshelf takes it. An empty one: forget it."""
    if not token:
        try:
            PODS_KEY_FILE.unlink()
        except FileNotFoundError:
            pass
        return {"ok": True, "forgot": True}
    url, _ = abs_conn()
    if not url:
        return {"ok": False, "error": "Audiobookshelf isn't among your apps here: install it, or set ABS_URL in the settings file."}
    try:
        me = abs_json("me", timeout=10, token=token)
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "Audiobookshelf didn't take that key." if e.code in (401, 403) else f"Audiobookshelf said {e.code}."}
    except (OSError, ValueError):
        return {"ok": False, "error": "Audiobookshelf didn't answer. Is it running?"}
    write_private(PODS_KEY_FILE, json.dumps({"token": token}))
    return {"ok": True, "user": me.get("username") or ""}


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


# ------------------------------------------------ Audiobookshelf's side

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


# ------------------------------------------------ the folders themselves

def pods_roots():
    """(kind, folder as adlerOS writes it under /user, its real folder)."""
    out = []
    for kind, key, default in (("book", "AUDIOBOOKS_DIR", "Media/Audiobooks"), ("podcast", "PODCASTS_DIR", "Media/Podcasts")):
        rel = install_setting(key, default).strip("/")
        if not places_on():
            continue
        _, real = locate(f"/user/{rel}")
        if real and real.is_dir():
            out.append((kind, rel, real))
    return out


def pods_natural(name):
    return [int(p) if p.isdigit() else p.casefold() for p in re.split(r"(\d+)", name)]


def pods_tags(path, st):
    key = str(path)
    got = _pods["tags"].get(key)
    if got and got[0] == st.st_size and got[1] == st.st_mtime:
        return got[2]
    tags = musictags.read_tags(path)
    _pods["tags"][key] = (st.st_size, st.st_mtime, tags)
    return tags


def pods_clean_title(stem):
    """A file's name as a chapter's: without its number in front."""
    return re.sub(r"^\s*\d{1,4}\s*[-._)]\s*", "", stem).strip() or stem


def pods_scan():
    """Every book and podcast in the folders: (items, {id: (folder, files)})."""
    items, files = [], {}
    seen = set()
    for kind, rel, root in pods_roots():
        try:
            entries = sorted(root.iterdir(), key=lambda p: pods_natural(p.name))
        except OSError:
            continue
        for entry in entries:
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                found = [p for p in entry.rglob("*") if p.suffix.lower() in PODS_SUFFIXES and not any(x.startswith(".") for x in p.relative_to(entry).parts)]
            elif entry.suffix.lower() in PODS_SUFFIXES:
                found = [entry]
            else:
                continue
            if not found:
                continue
            listed = []
            for p in found:
                try:
                    st = p.stat()
                except OSError:
                    continue
                listed.append((p, st, pods_tags(p, st)))
            if not listed:
                continue
            item_id = f"{rel}/{entry.name}"
            if item_id in seen:
                continue
            seen.add(item_id)
            genres = [str(t.get("genre") or "").lower() for _, _, t in listed]
            is_pod = kind == "podcast" or sum(g == "podcast" for g in genres) * 2 > len(genres)
            first = listed[0][2]
            albums = {t.get("album") for _, _, t in listed if t.get("album")}
            artists = [t.get("albumArtist") or (t.get("artists") or [None])[0] for _, _, t in listed]
            author = max(set(a for a in artists if a), key=artists.count, default="")
            title = entry.name if entry.is_dir() else (first.get("title") or entry.stem)
            if entry.is_dir() and len(albums) == 1 and not is_pod:
                title = albums.pop() or title
            if is_pod:
                listed.sort(key=lambda x: pods_episode_date(x[0], x[2], x[1]), reverse=True)
            else:
                listed.sort(key=lambda x: (x[2].get("disc") or 1, x[2].get("track") or 99999, pods_natural(str(x[0].relative_to(entry if entry.is_dir() else entry.parent)))))
            cover = any(t.get("cover") for _, _, t in listed) or (entry.is_dir() and any(
                c.stem.lower() in musictags.COVER_NAMES and c.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") for c in entry.iterdir()))
            items.append({"id": item_id, "kind": "podcast" if is_pod else "book", "title": title, "author": author,
                          "duration": round(sum(t.get("duration") or 0 for _, _, t in listed), 1), "cover": bool(cover),
                          "added": max(st.st_mtime for _, st, _ in listed), "count": len(listed)})
            files[item_id] = (entry, listed)
    return items, files


def pods_episode_date(path, tags, st):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", path.name)
    if m:
        try:
            return calendar.timegm((int(m[1]), int(m[2]), int(m[3]), 12, 0, 0))
        except (ValueError, OverflowError):
            pass
    return st.st_mtime


def pods_local():
    with _pods_lock:
        if _pods["items"] is None or time.time() - _pods["at"] > PODS_FRESH:
            _pods["items"], _pods["files"] = pods_scan()
            _pods["at"] = time.time()
        return _pods["items"], _pods["files"]


def pods_rel(entry, path):
    return str(path.relative_to(entry)) if entry.is_dir() else path.name


def pods_local_episode(item_id, entry, p, st, t):
    return {"id": item_id, "ep": pods_rel(entry, p), "title": t.get("title") or pods_clean_title(p.stem),
            "date": pods_episode_date(p, t, st), "duration": t.get("duration") or 0}


def pods_local_library():
    items, files = pods_local()
    episodes = []
    by_id = {i["id"]: i for i in items}
    for item_id, (entry, listed) in files.items():
        if by_id[item_id]["kind"] != "podcast":
            continue
        for p, st, t in listed[:10]:
            episodes.append({**pods_local_episode(item_id, entry, p, st, t), "show": by_id[item_id]["title"]})
    episodes.sort(key=lambda e: e["date"] or 0, reverse=True)
    return {"items": items, "episodes": episodes[:40], "progress": pods_progress(), "libraries": []}


def pods_local_item(item_id):
    items, files = pods_local()
    item = next((i for i in items if i["id"] == item_id), None)
    if not item:
        return None
    entry, listed = files[item_id]
    out = {**item, "description": "", "narrator": "", "year": ""}
    first = listed[0][2]
    out["year"] = str(first.get("year") or "")[:4]
    if item["kind"] == "book":
        at, chapters = 0.0, []
        for p, _, t in listed:
            d = t.get("duration") or 0
            chapters.append({"title": t.get("title") or pods_clean_title(p.stem), "start": round(at, 2), "end": round(at + d, 2)})
            at += d
        out["chapters"] = chapters
        out["description"] = pods_text(musictags.read_comment(listed[0][0]) or "")
    else:
        eps = []
        for p, st, t in listed:
            e = pods_local_episode(item_id, entry, p, st, t)
            e["description"] = pods_text(musictags.read_comment(p) or "")[:1500] if len(eps) < 150 else ""
            eps.append(e)
        out["episodes"] = eps
    return out


def pods_local_file(item_id, name):
    """The real file of a book's chapter or a podcast's episode, or None."""
    _, files = pods_local()
    if item_id not in files:
        return None
    entry, listed = files[item_id]
    return next((p for p, _, _ in listed if pods_rel(entry, p) == name), None)


def pods_local_play(item_id, ep):
    _, files = pods_local()
    if item_id not in files:
        raise LookupError("no such book")
    entry, listed = files[item_id]
    q = urllib.parse.quote
    track = lambda p, t, start: {"url": f"/api/podcasts/file?id={q(item_id, safe='')}&f={q(pods_rel(entry, p), safe='')}",
                                 "start": round(start, 2), "duration": t.get("duration") or 0, "title": t.get("title") or pods_clean_title(p.stem)}
    if ep:
        found = next(((p, t) for p, _, t in listed if pods_rel(entry, p) == ep), None)
        if not found:
            raise LookupError("no such episode")
        tracks = [track(found[0], found[1], 0)]
        chapters = []
    else:
        tracks, at = [], 0.0
        for p, _, t in listed:
            tracks.append(track(p, t, at))
            at += t.get("duration") or 0
        chapters = [{"title": x["title"], "start": x["start"], "end": round(x["start"] + x["duration"], 2)} for x in tracks]
    progress = pods_progress().get(f"{item_id}|{ep}", {})
    duration = round(sum(x["duration"] for x in tracks), 2)
    current = 0 if progress.get("done") else progress.get("t") or 0
    return {"session": None, "tracks": tracks, "chapters": chapters, "duration": duration, "current": current}


def pods_progress():
    try:
        data = json.loads(PODS_PROGRESS.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def pods_progress_set(key, **change):
    with _pods_progress_lock:
        data = pods_progress()
        now = {**data.get(key, {}), **change, "at": time.time()}
        data[key] = now
        write_private(PODS_PROGRESS, json.dumps(data, separators=(",", ":")))
        return now


def pods_cover(item_id, width):
    """(mime, bytes) of a book's or a podcast's picture, or None."""
    if ABS_ID_RE.match(item_id):
        try:
            with abs_open(f"items/{item_id}/cover", {"width": width, "format": "webp"}, timeout=20) as r:
                ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                return (ctype, r.read(8 * 1024 * 1024)) if ctype.startswith("image/") else None
        except (urllib.error.HTTPError, OSError, LookupError):
            return None
    _, files = pods_local()
    if item_id not in files:
        return None
    entry, listed = files[item_id]
    if entry.is_dir():
        try:
            for child in sorted(entry.iterdir()):
                if child.stem.lower() in musictags.COVER_NAMES and child.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                    return INLINE_TYPES[child.suffix.lower()], child.read_bytes()
        except OSError:
            pass
    for p, _, t in listed:
        if t.get("cover"):
            found = musictags.read_cover(p)
            if found:
                return found
    return None


# -------------------------------------------------------------- documents

# Documents: your papers as Paperless-ngx has them (titles, correspondents,
# types, tags, dates, the words it read in them), through its API with
# PAPERLESS_TOKEN (Paperless: My Profile, API Auth Token). The files in
# storage/Documents are only numbers (0000001.pdf): the rest is in
# Paperless's database. The page never sees the token. Paperless is at
# PAPERLESS_URL, else this machine's Tailscale address and its port.
PAPERLESS_ORDER = ("created", "-created", "added", "-added", "title", "-title", "correspondent__name", "-correspondent__name",
                   "archive_serial_number", "-archive_serial_number", "page_count", "-page_count")
PAPERLESS_LIST_FIELDS = "id,title,correspondent,document_type,tags,created,added,page_count,mime_type,archive_serial_number,original_file_name,notes"
UPLOAD_PAPERLESS_LIMIT = 200 * 1024 * 1024
_paperless = {"version": None}


def paperless():
    """(url, token), or (url or None, None) when there's no token."""
    url = install_setting("PAPERLESS_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] in ("paperless-ngx", "paperless")), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    return url, install_setting("PAPERLESS_TOKEN") or None


def paperless_open(path, query=None, data=None, method="GET", headers=None, timeout=30):
    url, token = paperless()
    if not url or not token:
        raise LookupError("not set up")
    # The newest API it speaks (it says, once asked): without, Paperless answers as its first.
    accept = "application/json" + (f"; version={_paperless['version']}" if _paperless["version"] else "")
    request = urllib.request.Request(f"{url}/api/{path}" + (f"?{urllib.parse.urlencode(query, doseq=True)}" if query else ""),
                                     data=data, method=method, headers={"Authorization": f"Token {token}", "Accept": accept, **(headers or {})})
    r = urllib.request.urlopen(request, timeout=timeout)
    if not _paperless["version"] and (r.headers.get("X-Api-Version") or "").isdigit():
        _paperless["version"] = r.headers["X-Api-Version"]
    return r


def paperless_post_file(name, data):
    """A file for Paperless to read: (status, reply), the reply with its task's id."""
    boundary = secrets.token_hex(16)
    quoted = name.replace('"', "_").replace("\r", "_").replace("\n", "_")
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{quoted}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    try:
        with paperless_open("documents/post_document/", data=body, method="POST", timeout=120,
                            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}) as r:
            task = json.loads(r.read() or b'""')
    except LookupError:
        return 409, {"error": "Documents isn't set up"}
    except urllib.error.HTTPError as e:
        return (e.code if e.code in (400, 401, 403, 413) else 502), {"error": f"Paperless said {e.code}"}
    except OSError as e:
        return 502, {"error": f"can't reach Paperless ({e})"}
    return 200, {"ok": True, "task": task}


def paperless_json(path, query=None, body=None, method="GET"):
    data = json.dumps(body).encode() if body is not None else None
    with paperless_open(path, query, data, method, {"Content-Type": "application/json"} if data else None) as r:
        return json.loads(r.read())


def paperless_all(path):
    """Every one of a list (tags, correspondents…), page by page."""
    out, page = [], 1
    while page <= 50:
        got = paperless_json(path, {"page": page, "page_size": 250})
        out += got.get("results") or []
        if not got.get("next"):
            break
        page += 1
    return out


def documents_status():
    url, token = paperless()
    out = {"url": url, "configured": bool(url and token)}
    if not url:
        return {**out, "error": "nopaperless"}
    if not token:
        return {**out, "error": "notoken"}
    try:
        got = paperless_json("documents/", {"page_size": 1, "fields": "id"})
        out.update(ok=True, count=got.get("count", 0), version=_paperless["version"])
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"paperless {e.code}"
    except (OSError, ValueError) as e:
        out["error"] = f"unreachable ({e})"
    return out


def documents_query(query):
    """Only these of the page's query, each as Paperless wants it."""
    out = {"fields": PAPERLESS_LIST_FIELDS, "truncate_content": "true"}
    for k in ("page", "page_size", "ordering", "query", "title_content", "tags__id__all", "tags__id__in", "correspondent__id",
              "document_type__id", "is_in_inbox", "created__date__gte", "created__date__lte"):
        v = query.get(k, [None])[0]
        if v is None or v == "":
            continue
        if k in ("page", "page_size", "correspondent__id", "document_type__id") and not (v.isdigit() and 0 < int(v) <= (100 if k == "page_size" else 10 ** 9)):
            raise ValueError(f"{k}: a number")
        if k in ("tags__id__all", "tags__id__in") and not re.fullmatch(r"\d+(,\d+){0,30}", v):
            raise ValueError(f"{k}: numbers")
        if k == "ordering" and v not in PAPERLESS_ORDER:
            raise ValueError("ordering: not one Documents knows")
        if k == "is_in_inbox" and v not in ("true", "false"):
            raise ValueError("is_in_inbox: true or false")
        if k.startswith("created__") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            raise ValueError(f"{k}: a date")
        if k in ("query", "title_content") and len(v) > 300:
            raise ValueError(f"{k}: too long")
        out[k] = v
    if "query" in out:
        out.pop("fields")  # a search's hits come with Paperless's own (where it matched)
    return out


# --------------------------------------------------------------- calendar

# Calendar: your calendars as your CalDAV server has them (Radicale, in a
# homelab), read and written: CALDAV_USER and CALDAV_PASSWORD, at CALDAV_URL, else
# Radicale at this machine's Tailscale address and its port. Found the way
# CalDAV says (the address's principal, its calendar home, the calendars in
# it); each calendar's events kept until its ctag (or sync token) changes,
# looked at again at most every CALDAV_FRESH seconds. The page never sees
# the password; it asks for days, in its own time zone, and gets each
# repeat worked out (ical.py). A change (calendar_write) is made to the
# item as the server has it now, sent only if nobody changed it meanwhile
# (If-Match), everything in it you didn't change kept as it was.
DAV = {"d": "DAV:", "c": "urn:ietf:params:xml:ns:caldav", "cs": "http://calendarserver.org/ns/", "i": "http://apple.com/ns/ical/"}
CALDAV_FRESH = 30
CALDAV_MAX_DAYS = 430
_caldav = {"key": None, "home": None, "calendars": None, "at": 0, "events": {}}
_caldav_lock = threading.Lock()


def caldav():
    """(url, (user, password)), or (url or None, None) without a login."""
    url = install_setting("CALDAV_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "radicale"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    user, password = install_setting("CALDAV_USER"), install_setting("CALDAV_PASSWORD")
    return url, ((user, password) if user and password else None)


def dav(method, url, login, body=None, depth=None, timeout=20):
    """(the URL it answered at, its body). Redirects followed here (urllib
    won't, for PROPFIND), only on the same server: the login goes nowhere else."""
    headers = {"Authorization": "Basic " + base64.b64encode(f"{login[0]}:{login[1]}".encode()).decode(),
               "Content-Type": "application/xml; charset=utf-8"}
    if depth is not None:
        headers["Depth"] = depth
    origin = urllib.parse.urlsplit(url)
    for _ in range(5):
        request = urllib.request.Request(url, data=body.encode() if body else None, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as r:
                return r.geturl(), r.read(20 * 1024 * 1024)
        except urllib.error.HTTPError as e:
            target = e.headers.get("Location") if e.code in (301, 302, 303, 307, 308) else None
            if not target:
                raise
            nxt = urllib.parse.urlsplit(urllib.parse.urljoin(url, target))
            if nxt.hostname != origin.hostname or nxt.scheme not in (origin.scheme, "https"):
                raise
            url = nxt.geturl()
    raise OSError("too many redirects")


def dav_responses(data):
    """A multistatus: [(href, {tag: element})], each response's found props."""
    out = []
    for response in ElementTree.fromstring(data).findall("d:response", DAV):
        href = response.findtext("d:href", "", DAV).strip()
        found = {}
        for stat in response.findall("d:propstat", DAV):
            if " 200" not in (stat.findtext("d:status", "", DAV) or " 200"):
                continue
            for p in stat.find("d:prop", DAV) if stat.find("d:prop", DAV) is not None else []:
                found[p.tag] = p
        out.append((href, found))
    return out


def dav_href(element):
    return (element.findtext("d:href", "", DAV) if element is not None else "").strip()


def caldav_home(url, login):
    """Its calendar home: the principal's, found from the address (or from
    /.well-known/caldav, if the address isn't the server's DAV root)."""
    ask = ('<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop>'
           '<d:current-user-principal/><c:calendar-home-set/></d:prop></d:propfind>')
    for start in (url + "/", urllib.parse.urljoin(url + "/", "/.well-known/caldav")):
        try:
            at, data = dav("PROPFIND", start, login, ask, "0")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise
            continue
        found = (dav_responses(data) or [("", {})])[0][1]
        home = dav_href(found.get(f"{{{DAV['c']}}}calendar-home-set"))
        if home:
            return urllib.parse.urljoin(at, home)
        principal = dav_href(found.get(f"{{{DAV['d']}}}current-user-principal"))
        if principal:
            at, data = dav("PROPFIND", urllib.parse.urljoin(at, principal), login, ask, "0")
            home = dav_href((dav_responses(data) or [("", {})])[0][1].get(f"{{{DAV['c']}}}calendar-home-set"))
            if home:
                return urllib.parse.urljoin(at, home)
    raise LookupError("no calendars there")


def caldav_calendars(home, login):
    """The calendars in a home that hold events: [{id, href, name, color, tag}]."""
    ask = ('<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:cs="http://calendarserver.org/ns/" '
           'xmlns:i="http://apple.com/ns/ical/"><d:prop><d:resourcetype/><d:displayname/><i:calendar-color/><i:calendar-order/>'
           '<c:supported-calendar-component-set/><cs:getctag/><d:sync-token/></d:prop></d:propfind>')
    at, data = dav("PROPFIND", home, login, ask, "1")
    out = []
    for href, found in dav_responses(data):
        kind = found.get(f"{{{DAV['d']}}}resourcetype")
        if kind is None or kind.find("c:calendar", DAV) is None:
            continue
        comps = found.get(f"{{{DAV['c']}}}supported-calendar-component-set")
        if comps is not None and len(comps) and not any(c.get("name", "").upper() == "VEVENT" for c in comps):
            continue  # tasks only (or journal): not Calendar's
        full = urllib.parse.urljoin(at, href)
        color = (found.get(f"{{{DAV['i']}}}calendar-color").text or "").strip() if f"{{{DAV['i']}}}calendar-color" in found else ""
        name = (found[f"{{{DAV['d']}}}displayname"].text or "").strip() if f"{{{DAV['d']}}}displayname" in found else ""
        tag = "".join((found[k].text or "") for k in (f"{{{DAV['cs']}}}getctag", f"{{{DAV['d']}}}sync-token") if k in found)
        order = (found[f"{{{DAV['i']}}}calendar-order"].text or "").strip() if f"{{{DAV['i']}}}calendar-order" in found else ""
        out.append({"id": hashlib.sha1(full.encode()).hexdigest()[:12], "href": full,
                    "name": name or urllib.parse.unquote(href.rstrip("/").rsplit("/", 1)[-1]),
                    "color": color if re.fullmatch(r"#[0-9a-fA-F]{3,8}", color) else "", "tag": tag,
                    "order": int(order) if order.lstrip("-").isdigit() else 10 ** 6})
    # In the order your calendar apps put them (calendar-order), else by name.
    return sorted(out, key=lambda c: (c["order"], c["name"].lower()))


def caldav_events(cal, login):
    """A calendar's items, from one REPORT: [{path, etag, events}], each
    event read (ical.events) and knowing its item's path."""
    ask = ('<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:getetag/><c:calendar-data/>'
           '</d:prop><c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT"/></c:comp-filter></c:filter></c:calendar-query>')
    at, data = dav("REPORT", cal["href"], login, ask, "1", timeout=60)
    items = []
    for href, found in dav_responses(data):
        item = found.get(f"{{{DAV['c']}}}calendar-data")
        if item is None or not item.text:
            continue
        path = urllib.parse.urlsplit(urllib.parse.urljoin(at, href)).path
        events = []
        for vcal in ical.parse(item.text):
            if vcal["name"] == "VCALENDAR":
                events += [{**e, "href": path} for e in ical.events(vcal)]
        items.append({"path": path, "events": events})
    return items


def calendar_state():
    """The calendars, their events up to date (asked again after
    CALDAV_FRESH seconds; a calendar's events only when its tag moved)."""
    url, login = caldav()
    if not url or not login:
        raise LookupError("not set up")
    with _caldav_lock:
        key = (url, login)
        if _caldav["key"] != key:
            _caldav.update(key=key, home=None, calendars=None, at=0, events={})
        if _caldav["calendars"] is None or time.time() - _caldav["at"] > CALDAV_FRESH:
            if not _caldav["home"]:
                _caldav["home"] = caldav_home(url, login)
            calendars = caldav_calendars(_caldav["home"], login)
            kept = {}
            for cal in calendars:
                old = _caldav["events"].get(cal["href"])
                kept[cal["href"]] = old if old and old[0] == cal["tag"] and cal["tag"] else (cal["tag"], caldav_events(cal, login))
            _caldav.update(calendars=calendars, events=kept, at=time.time())
        return _caldav["calendars"], _caldav["events"]


# Writing: one item (an .ics: an event, its moved or changed occurrences)
# fetched as it is now, changed, and put back if it hasn't changed since.
def dav_raw(method, url, login, body=None, headers=None, timeout=30):
    """(status, headers, body) of one request; an HTTPError as it comes."""
    h = {"Authorization": "Basic " + base64.b64encode(f"{login[0]}:{login[1]}".encode()).decode(), **(headers or {})}
    request = urllib.request.Request(url, data=body.encode() if isinstance(body, str) else body, method=method, headers=h)
    with urllib.request.urlopen(request, timeout=timeout) as r:
        return r.status, r.headers, r.read(5 * 1024 * 1024)


def calendar_fields(f, viewer):
    """What the page sent (an event's name, place, times…), checked."""
    if not isinstance(f, dict):
        raise ValueError("event: an object")
    out = {}
    for key, limit in (("title", 500), ("location", 500), ("notes", 20000)):
        if key in f:
            if not isinstance(f[key], str) or len(f[key]) > limit:
                raise ValueError(f"{key}: text, up to {limit}")
            out[key] = f[key]
    if "start" in f or "end" in f:
        all_day = bool(f.get("allDay"))
        try:
            if all_day:
                start, end = datetime.date.fromisoformat(f["start"]), datetime.date.fromisoformat(f["end"])
            else:
                start = datetime.datetime.fromisoformat(f["start"].replace("Z", "+00:00"))
                end = datetime.datetime.fromisoformat(f["end"].replace("Z", "+00:00"))
                if not start.tzinfo or not end.tzinfo:
                    raise ValueError
        except (KeyError, TypeError, ValueError):
            raise ValueError("start, end: dates (all day) or times with their zone")
        if end < start or (all_day and end == start):
            raise ValueError("it ends before it starts")
        out.update(allDay=all_day, start=start, end=end)
    if "travel" in f:
        if not isinstance(f["travel"], int) or not 0 <= f["travel"] <= 24 * 60:
            raise ValueError("travel: minutes, up to a day")
        out["travel"] = f["travel"]
    if "repeat" in f:
        if f["repeat"] is not None and not isinstance(f["repeat"], dict):
            raise ValueError("repeat: a rule, or none")
        out["repeat"] = f["repeat"]
    if "calendar" in f:
        out["calendar"] = str(f["calendar"])
    return out


def cal_master(vcal):
    events = [c for c in vcal["children"] if c["name"] == "VEVENT"]
    master = next((c for c in events if ical.prop(c, "RECURRENCE-ID")[1] is None), None)
    return master, events


def cal_start(comp, tzs):
    """A component's start, and its zone (None: floating or all day)."""
    start = ical.value_of(*ical.prop(comp, "DTSTART"), tzs)
    zone = start.tzinfo if isinstance(start, datetime.datetime) else None
    return start, zone


def cal_wall(value, zone, viewer):
    """A time as the event's clock shows it (floating: the viewer's), or a date."""
    if isinstance(value, datetime.datetime):
        if value.tzinfo is None:
            return value
        return value.astimezone(zone or viewer).replace(tzinfo=None)
    return value


def cal_aware(wall, zone, viewer):
    return wall.replace(tzinfo=zone or viewer) if isinstance(wall, datetime.datetime) else wall


def cal_encode(comp, name, wall, zone, all_day, floating=False):
    """NAME (DTSTART, DTEND, RECURRENCE-ID) set from an event-clock time or a date."""
    if all_day:
        params, value = ical.when_text(wall if not isinstance(wall, datetime.datetime) else wall.date(), None)
    elif floating:
        params, value = {}, wall.strftime("%Y%m%dT%H%M%S")
    else:
        params, value = ical.when_text(wall.replace(tzinfo=zone), zone)
    ical.put(comp, name, value, params)


def cal_until_text(day, zone, all_day, floating):
    """UNTIL for a last day: the date (all day), the end of that day."""
    if all_day:
        return day.strftime("%Y%m%d")
    end = datetime.datetime.combine(day, datetime.time(23, 59, 59))
    if floating:
        return end.strftime("%Y%m%dT%H%M%S")
    return end.replace(tzinfo=zone).astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def cal_rule(repeat, zone, all_day, floating):
    if repeat is None:
        return None
    rule = dict(repeat)
    if rule.get("until"):
        try:
            rule["untilText"] = cal_until_text(datetime.date.fromisoformat(rule["until"]), zone, all_day, floating)
        except (TypeError, ValueError):
            raise ValueError("repeat until: a day")
    return ical.rrule_text(rule)


def cal_stamp(comp, bump=True):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ical.put(comp, "DTSTAMP", now)
    ical.put(comp, "LAST-MODIFIED", now)
    if bump:
        seq = ical.prop(comp, "SEQUENCE")[1]
        ical.put(comp, "SEQUENCE", str(int(seq) + 1 if (seq or "").strip().isdigit() else 1))


def cal_text(comp, f):
    for key, name in (("title", "SUMMARY"), ("location", "LOCATION"), ("notes", "DESCRIPTION")):
        if key in f:
            if f[key].strip() or key == "title":
                ical.put(comp, name, ical.escape(f[key].strip() if key != "notes" else f[key]))
            else:
                ical.remove(comp, name)
    if "travel" in f:
        if f["travel"]:
            ical.put(comp, "X-APPLE-TRAVEL-DURATION", f"PT{f['travel']}M", {"VALUE": "DURATION"})
        else:
            ical.remove(comp, "X-APPLE-TRAVEL-DURATION", "X-APPLE-TRAVEL-START", "X-APPLE-TRAVEL-RETURN", "X-APPLE-TRAVEL-RETURN-DURATION")


def cal_zones_used(vcal):
    """Each TZID its events use has its VTIMEZONE (made from zoneinfo where it's missing)."""
    have = {ical.prop(c, "TZID")[1] for c in vcal["children"] if c["name"] == "VTIMEZONE"}
    used = {params.get("TZID") for c in vcal["children"] if c["name"] == "VEVENT" for _, params, _ in c["props"] if params.get("TZID")}
    for tzid in sorted(t for t in used - have if t):
        zone = ical.named_zone(tzid)
        if zone:
            vcal["children"].insert(0, ical.vtimezone(zone))


def cal_shift(value, days, clock, all_day):
    """A start of the series moved by days, at the series' new clock time (or a date)."""
    day = (value.date() if isinstance(value, datetime.datetime) else value) + datetime.timedelta(days=days)
    return day if all_day or clock is None else datetime.datetime.combine(day, clock)


def cal_times(comp, f, zone, viewer, floating):
    """DTSTART and DTEND from the page's start and end (DURATION gives way)."""
    all_day = f["allDay"]
    ical.remove(comp, "DURATION")
    if all_day:
        cal_encode(comp, "DTSTART", f["start"], None, True)
        cal_encode(comp, "DTEND", f["end"], None, True)
    else:
        cal_encode(comp, "DTSTART", cal_wall(f["start"], zone, viewer), zone, False, floating)
        cal_encode(comp, "DTEND", cal_wall(f["end"], zone, viewer), zone, False, floating)


def calendar_find(path, calendars):
    """The calendar an item's path is in (a path from this server's calendars only)."""
    for cal in calendars:
        root = urllib.parse.urlsplit(cal["href"]).path
        if isinstance(path, str) and path.startswith(root) and path.endswith(".ics") and "/../" not in path and "?" not in path:
            return cal
    raise ValueError("not an item of your calendars")


def calendar_write(body, viewer):
    """A change from the page: create, update (scope all, this, future) or
    delete (the same). The item is fetched as it is now and put back only
    if nobody changed it meanwhile."""
    url, login = caldav()
    if not url or not login:
        raise LookupError("not set up")
    calendars, _ = calendar_state()
    action = body.get("action")
    f = calendar_fields(body.get("event") or {}, viewer)
    origin = urllib.parse.urlsplit(calendars[0]["href"]) if calendars else None
    absolute = lambda path: f"{origin.scheme}://{origin.netloc}{path}"
    target = next((c for c in calendars if c["id"] == f.get("calendar")), None) if f.get("calendar") else None
    if action == "create":
        cal = target or (calendars[0] if calendars else None)
        if not cal:
            raise LookupError("no calendars")
        if "start" not in f:
            raise ValueError("start, end: when it is")
        uid = f"{secrets.token_hex(16)}@adleros"
        zone = None if f["allDay"] else viewer
        vevent = {"name": "VEVENT", "props": [("UID", {}, uid)], "children": []}
        cal_times(vevent, f, zone, viewer, False)
        cal_text(vevent, {"title": "", **f})
        if f.get("repeat"):
            ical.add(vevent, "RRULE", cal_rule(f["repeat"], zone, f["allDay"], False))
        ical.put(vevent, "CREATED", datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        ical.put(vevent, "SEQUENCE", "0")
        cal_stamp(vevent, bump=False)
        vcal = {"name": "VCALENDAR", "props": [("VERSION", {}, "2.0"), ("PRODID", {}, "-//adlerOS//Calendar//EN"), ("CALSCALE", {}, "GREGORIAN")],
                "children": [vevent]}
        cal_zones_used(vcal)
        path = urllib.parse.urlsplit(cal["href"]).path.rstrip("/") + f"/{uid.split('@')[0]}.ics"
        dav_raw("PUT", absolute(path), login, ical.serialize([vcal]), {"Content-Type": "text/calendar; charset=utf-8", "If-None-Match": "*"})
        _caldav["at"] = 0
        return {"ok": True, "href": path}

    path = body.get("href")
    cal = calendar_find(path, calendars)
    scope = body.get("scope") or "all"
    if scope not in ("all", "this", "future"):
        raise ValueError("scope: all, this or future")
    status, headers, data = dav_raw("GET", absolute(path), login)
    etag = headers.get("ETag")
    parsed = [c for c in ical.parse(data.decode("utf-8", "replace"))]
    vcal = next((c for c in parsed if c["name"] == "VCALENDAR"), None)
    if not vcal:
        raise ValueError("that item isn't a calendar's")
    tzs = ical.zones(vcal)
    master, events = cal_master(vcal)
    original = body.get("original")
    try:
        original = (datetime.datetime.fromisoformat(original.replace("Z", "+00:00")) if "T" in original
                    else datetime.date.fromisoformat(original)) if original else None
    except (AttributeError, ValueError):
        raise ValueError("original: the occurrence's start")
    repeating = master is not None and ical.prop(master, "RRULE")[1] is not None
    if not repeating:
        scope = "all"
    base = master or (events[0] if events else None)
    if base is None:
        raise ValueError("no event in that item")
    start0, zone = cal_start(base, tzs)
    all_day0 = not isinstance(start0, datetime.datetime)
    floating = isinstance(start0, datetime.datetime) and start0.tzinfo is None
    occ_wall = cal_wall(original, zone, viewer) if original is not None else cal_wall(start0, zone, viewer)
    if all_day0 and isinstance(occ_wall, datetime.datetime):
        occ_wall = occ_wall.date()

    def rid_of(comp):
        rid = ical.value_of(*ical.prop(comp, "RECURRENCE-ID"), tzs)
        if rid is None:
            return None
        w = cal_wall(rid, zone, viewer)
        return w.date() if all_day0 and isinstance(w, datetime.datetime) else w

    def match(comp):
        return rid_of(comp) == occ_wall

    def send(text, at=path, new=False):
        h = {"Content-Type": "text/calendar; charset=utf-8", **({"If-None-Match": "*"} if new else {"If-Match": etag} if etag else {})}
        dav_raw("PUT", absolute(at), login, text, h)

    def first_start():
        return cal_wall(start0, zone, viewer)

    if action == "delete":
        if scope == "all" or (scope == "future" and occ_wall == (first_start() if not all_day0 else start0)):
            dav_raw("DELETE", absolute(path), login, None, {"If-Match": etag} if etag else {})
        elif scope == "this":
            vcal["children"] = [c for c in vcal["children"] if not (c["name"] == "VEVENT" and c is not master and match(c))]
            cal_encode(master, "EXDATE__", occ_wall, zone, all_day0, floating)
            # EXDATE adds to any there (put would replace them): moved from the placeholder.
            i = next(i for i, (k, _, _) in enumerate(master["props"]) if k == "EXDATE__")
            name, params, value = master["props"][i]
            master["props"][i] = ("EXDATE", params, value)
            cal_stamp(master)
            send(ical.serialize(parsed))
        else:
            cal_split(master, vcal, occ_wall, zone, all_day0, floating, rid_of, tzs, viewer)
            cal_stamp(master)
            send(ical.serialize(parsed))
        _caldav["at"] = 0
        return {"ok": True}

    if action != "update":
        raise ValueError("action: create, update or delete")
    moving = target is not None and target["id"] != cal["id"]
    if moving and scope != "all":
        raise ValueError("one occurrence can't go to another calendar alone: change them all")
    times = "start" in f
    if scope == "this":
        comp = next((c for c in events if c is not master and match(c)), None)
        if comp is None:
            comp = {"name": "VEVENT", "props": [p for p in master["props"] if p[0] not in ("RRULE", "RDATE", "EXDATE", "RECURRENCE-ID", "DTSTAMP")],
                    "children": [json.loads(json.dumps(ch)) for ch in master["children"]]}
            comp["raw"] = {}
            cal_encode(comp, "RECURRENCE-ID", occ_wall, zone, all_day0, floating)
            vcal["children"].append(comp)
        if times:
            tz = zone if not f["allDay"] or all_day0 else zone
            cal_times(comp, f, tz if not all_day0 or f["allDay"] else viewer, viewer, floating)
        cal_text(comp, f)
        cal_stamp(comp)
        cal_zones_used(vcal)
        send(ical.serialize(parsed))
        _caldav["at"] = 0
        return {"ok": True}

    if scope == "future" and occ_wall != (first_start() if not all_day0 else start0):
        # The series ends before this one; a new one, from here on, gets the changes.
        new_uid = f"{secrets.token_hex(16)}@adleros"
        tail = {"name": "VEVENT", "props": [p for p in master["props"] if p[0] not in ("UID", "EXDATE", "DTSTAMP", "CREATED")],
                "children": [json.loads(json.dumps(ch)) for ch in master["children"]], "raw": {}}
        ical.put(tail, "UID", new_uid)
        moved = cal_split(master, vcal, occ_wall, zone, all_day0, floating, rid_of, tzs, viewer, tail=tail)
        cal_stamp(master)
        new_zone = zone if not (times and f["allDay"]) else None
        span = cal_span(master, tzs)
        if not times:
            f = {**f, "allDay": all_day0, "start": cal_aware(occ_wall, zone, viewer) if not all_day0 else occ_wall,
                 "end": (cal_aware(occ_wall, zone, viewer) + span) if not all_day0 else occ_wall + max(span, datetime.timedelta(days=1))}
        cal_times(tail, f, zone if not f["allDay"] else None, viewer, floating)
        cal_text(tail, f)
        if "repeat" in f:
            ical.remove(tail, "RRULE")
            if f["repeat"]:
                ical.add(tail, "RRULE", cal_rule(f["repeat"], zone or viewer, f["allDay"], floating))
        ical.put(tail, "SEQUENCE", "0")
        cal_stamp(tail, bump=False)
        new = {"name": "VCALENDAR", "props": [p for p in vcal["props"]], "children": [tail, *moved], "raw": {}}
        for m in moved:
            ical.put(m, "UID", new_uid)
        cal_zones_used(new)
        dest = target or cal
        new_path = urllib.parse.urlsplit(dest["href"]).path.rstrip("/") + f"/{new_uid.split('@')[0]}.ics"
        send(ical.serialize(parsed))
        send(ical.serialize([new]), new_path, new=True)
        _caldav["at"] = 0
        return {"ok": True}

    # All of it (or the one event): the master changed; a move in time moves
    # the whole series by as many days, at the new clock time, its skipped
    # and changed occurrences with it.
    comp = master or base
    if times:
        new_zone = zone if (not f["allDay"] and not all_day0) else (viewer if not f["allDay"] else None)
        new_start = cal_wall(f["start"], new_zone, viewer) if not f["allDay"] else f["start"]
        if repeating:
            days = ((new_start.date() if isinstance(new_start, datetime.datetime) else new_start)
                    - (occ_wall.date() if isinstance(occ_wall, datetime.datetime) else occ_wall)).days
            clock = new_start.time() if isinstance(new_start, datetime.datetime) else None
            first = cal_shift(cal_wall(start0, zone, viewer), days, clock, f["allDay"])
            length = (f["end"] - f["start"])
            f2 = {**f, "start": cal_aware(first, new_zone, viewer) if not f["allDay"] else first,
                  "end": (cal_aware(first, new_zone, viewer) + length) if not f["allDay"] else first + length}
            cal_times(comp, f2, new_zone, viewer, floating and not f["allDay"])
            exdates = [x for p, v in ical.props(comp, "EXDATE") for x in ical.values_of(p, v, tzs)]
            ical.remove(comp, "EXDATE")
            for x in exdates:
                cal_encode(comp, "EXDATE__", cal_shift(cal_wall(x, zone, viewer), days, clock, f["allDay"]), new_zone, f["allDay"], floating)
                i = next(i for i, (k, _, _) in enumerate(comp["props"]) if k == "EXDATE__")
                comp["props"][i] = ("EXDATE",) + comp["props"][i][1:]
            for c in events:
                if c is not comp and ical.prop(c, "RECURRENCE-ID")[1] is not None:
                    cal_encode(c, "RECURRENCE-ID", cal_shift(rid_of(c), days, clock, f["allDay"]), new_zone, f["allDay"], floating)
            if f["allDay"] != all_day0 and ical.prop(comp, "RRULE")[1] and "UNTIL=" in ical.prop(comp, "RRULE")[1].upper():
                rule = ical.prop(comp, "RRULE")[1]
                until = ical.value_of({}, re.search(r"UNTIL=([0-9TZ]+)", rule, re.I).group(1), {})
                day = until.date() if isinstance(until, datetime.datetime) else until
                ical.put(comp, "RRULE", re.sub(r"UNTIL=[0-9TZ]+", "UNTIL=" + cal_until_text(day, new_zone, f["allDay"], floating), rule, flags=re.I))
        else:
            cal_times(comp, f, new_zone, viewer, floating and not f["allDay"])
        zone = new_zone
    cal_text(comp, f)
    if "repeat" in f:
        ical.remove(comp, "RRULE")
        if f["repeat"]:
            is_all_day = f["allDay"] if times else all_day0
            ical.add(comp, "RRULE", cal_rule(f["repeat"], zone or viewer, is_all_day, floating))
    cal_stamp(comp)
    cal_zones_used(vcal)
    text = ical.serialize(parsed)
    if moving:
        new_path = urllib.parse.urlsplit(target["href"]).path.rstrip("/") + "/" + path.rsplit("/", 1)[-1]
        dav_raw("PUT", absolute(new_path), login, text, {"Content-Type": "text/calendar; charset=utf-8", "If-None-Match": "*"})
        dav_raw("DELETE", absolute(path), login, None, {"If-Match": etag} if etag else {})
    else:
        send(text)
    _caldav["at"] = 0
    return {"ok": True}


def cal_span(comp, tzs):
    start = ical.value_of(*ical.prop(comp, "DTSTART"), tzs)
    end = ical.value_of(*ical.prop(comp, "DTEND"), tzs)
    if end is not None and type(end) is type(start):
        return end - start
    return ical.duration(ical.prop(comp, "DURATION")[1] or "") or (datetime.timedelta(days=1) if not isinstance(start, datetime.datetime) else datetime.timedelta(0))


def cal_split(master, vcal, occ_wall, zone, all_day, floating, rid_of, tzs, viewer, tail=None):
    """The series ends just before occ_wall: UNTIL the day (or second)
    before; a COUNT made the rest's (on tail, if there's one). Its skipped
    and changed occurrences from then on leave it: the changed ones
    returned (for tail's item), the skipped ones put on tail."""
    rule = ical.prop(master, "RRULE")[1] or ""
    count = re.search(r"COUNT=(\d+)", rule, re.I)
    if count and tail is not None:
        ev = ical.events({"name": "VCALENDAR", "props": [], "children": [*[c for c in vcal["children"] if c["name"] == "VTIMEZONE"], master]})[0]
        parsed = ical.rrule(ev["rrule"])
        before = sum(1 for w in ical.starts(ev, parsed, None, None, occ_wall if not isinstance(occ_wall, datetime.datetime) else occ_wall.date())
                     if (w if isinstance(w, datetime.datetime) or not isinstance(occ_wall, datetime.datetime) else datetime.datetime.combine(w, datetime.time.min)) < occ_wall)
        left = max(1, int(count.group(1)) - before)
        ical.put(tail, "RRULE", re.sub(r"COUNT=\d+", f"COUNT={left}", rule, flags=re.I))
    if all_day:
        until = (occ_wall - datetime.timedelta(days=1)).strftime("%Y%m%d")
    elif floating:
        until = (occ_wall - datetime.timedelta(seconds=1)).strftime("%Y%m%dT%H%M%S")
    else:
        until = (occ_wall.replace(tzinfo=zone) - datetime.timedelta(seconds=1)).astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rule = re.sub(r";?(COUNT|UNTIL)=[^;]*", "", rule, flags=re.I).strip(";")
    ical.put(master, "RRULE", f"{rule};UNTIL={until}")
    kept, later = [], []
    for p, v in ical.props(master, "EXDATE"):
        for x in ical.values_of(p, v, tzs):
            w = cal_wall(x, zone, viewer)
            (later if (w >= occ_wall if type(w) is type(occ_wall) else False) else kept).append((p, v, x))
    ical.remove(master, "EXDATE")
    for p, v, x in kept:
        ical.add(master, "EXDATE", ical.when_text(x, zone)[1] if isinstance(x, datetime.datetime) and x.tzinfo else v.split(",")[0], p)
    if tail is not None:
        for p, v, x in later:
            ical.add(tail, "EXDATE", v.split(",")[0], p)
    moved = []
    for c in list(vcal["children"]):
        if c["name"] == "VEVENT" and c is not master:
            rid = rid_of(c)
            if rid is not None and type(rid) is type(occ_wall) and rid >= occ_wall:
                vcal["children"].remove(c)
                moved.append(c)
    return moved


def calendar_status():
    url, login = caldav()
    out = {"url": url, "configured": bool(url and login)}
    if not url:
        return {**out, "error": "noserver"}
    if not login:
        return {**out, "error": "nologin"}
    try:
        calendars, _ = calendar_state()
        out.update(ok=True, calendars=[{k: c[k] for k in ("id", "name", "color")} for c in calendars])
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"caldav {e.code}"
    except LookupError:
        out["error"] = "nocalendars"
    except (OSError, ValueError, ElementTree.ParseError) as e:
        out["error"] = f"unreachable ({e})"
    return out


def calendar_events(query):
    """Every event on from…to (YYYY-MM-DD, the page's days, in its zone tz)."""
    first = query.get("from", [""])[0]
    last = query.get("to", [""])[0]
    try:
        first, last = datetime.date.fromisoformat(first), datetime.date.fromisoformat(last)
    except ValueError:
        raise ValueError("from, to: days (YYYY-MM-DD)")
    if not 0 <= (last - first).days <= CALDAV_MAX_DAYS:
        raise ValueError(f"from…to: up to {CALDAV_MAX_DAYS} days")
    viewer = ical.named_zone(query.get("tz", [""])[0][:64]) or datetime.timezone.utc
    calendars, events = calendar_state()
    out = []
    for cal in calendars:
        evs = [e for item in events.get(cal["href"], (None, []))[1] for e in item["events"]]
        for o in ical.expand(evs, first, last, viewer):
            out.append({**o, "calendar": cal["id"]})
    return {"calendars": [{k: c[k] for k in ("id", "name", "color")} for c in calendars], "events": out}


# ------------------------------------------------------------------ tasks

# Tasks: your to-dos as Vikunja has them (projects, each a list and a board
# of buckets; due dates, priorities, labels, repeats), through its API:
# VIKUNJA_TOKEN (Vikunja: Settings, API Tokens), or VIKUNJA_USER and
# VIKUNJA_PASSWORD (a login; its session kept here), at VIKUNJA_URL, else
# Vikunja at this machine's Tailscale address and its port. The page never
# sees them. Before it's connected, the same kept here (data/tasks.json):
# once it is, they're moved to Vikunja (a copy of them kept, as
# tasks-moved-<when>.json), so nothing you did meanwhile is lost.
TASKS_FILE = DATA / "tasks.json"
VIKUNJA_NULL = "0001-01-01T00:00:00Z"
_vikunja = {"jwt": None, "key": None}
_tasks_lock = threading.Lock()
TASK_FIELDS = ("title", "description", "done", "due", "priority", "labels", "repeat", "project", "color", "favorite")


def vikunja():
    """(api url, token or (user, password)), or (url or None, None)."""
    url = install_setting("VIKUNJA_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "vikunja"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    token = install_setting("VIKUNJA_TOKEN")
    user, password = install_setting("VIKUNJA_USER"), install_setting("VIKUNJA_PASSWORD")
    return (url + "/api/v1") if url else None, (token or ((user, password) if user and password else None))


def vk(method, path, body=None, query=None, again=True):
    """Vikunja's answer (JSON) to one request; LookupError without a login."""
    url, login = vikunja()
    if not url or not login:
        raise LookupError("not set up")
    if isinstance(login, tuple):
        if _vikunja["key"] != login or not _vikunja["jwt"]:
            r = urllib.request.Request(f"{url}/login", data=json.dumps({"username": login[0], "password": login[1], "long_token": True}).encode(),
                                       method="POST", headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=20) as answer:
                _vikunja.update(jwt=json.loads(answer.read())["token"], key=login)
        bearer = _vikunja["jwt"]
    else:
        bearer = login
    target = f"{url}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(target, data=data, method=method,
                               headers={"Authorization": f"Bearer {bearer}", **({"Content-Type": "application/json"} if data else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as answer:
            raw = answer.read(10 * 1024 * 1024)
            return json.loads(raw) if raw.strip() else None
    except urllib.error.HTTPError as e:
        if e.code == 401 and isinstance(login, tuple) and again:
            _vikunja["jwt"] = None  # its session ran out: log in again, once
            return vk(method, path, body, query, again=False)
        raise


def vk_all(path, query=None, limit=40):
    """Every page of a list."""
    out, page = [], 1
    while page <= limit:
        got = vk("GET", path, query={**(query or {}), "page": page, "per_page": 50})
        if not isinstance(got, list):
            break
        out += got
        if len(got) < 50:
            break
        page += 1
    return out


def task_text(html):
    """Vikunja's description (HTML) as text: paragraphs and lines kept."""
    if not html:
        return ""
    t = re.sub(r"(?i)<br\s*/?>", "\n", html)
    t = re.sub(r"(?i)</(p|h[1-6]|blockquote)>", "\n\n", t)  # a paragraph: a blank line after it
    t = re.sub(r"(?i)</(div|li)>", "\n", t)
    t = re.sub(r"(?i)<li[^>]*>", "• ", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("&nbsp;", " ").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'").replace("&amp;", "&")
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def task_html(text):
    """Text as Vikunja's editor writes it: a <p> a paragraph."""
    import html as html_lib
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    return "".join(f"<p>{html_lib.escape(p).replace(chr(10), '<br>')}</p>" for p in paras)


def vk_date(value):
    return None if not value or value.startswith("0001-") else value


REPEATS = {"daily": 86400, "weekly": 7 * 86400, "yearly": 365 * 86400}


def vk_task(t):
    """A Vikunja task as the page has them."""
    every, mode = t.get("repeat_after") or 0, t.get("repeat_mode") or 0
    repeat = None
    if mode == 1:
        repeat = {"kind": "monthly"}
    elif every:
        kind = next((k for k, v in REPEATS.items() if v == every), None)
        repeat = {"kind": kind} if kind else {"kind": "days", "days": max(1, every // 86400)}
        if mode == 2:
            repeat["fromDone"] = True
    return {"id": str(t["id"]), "project": str(t.get("project_id")), "title": t.get("title") or "", "description": task_text(t.get("description")),
            "done": bool(t.get("done")), "doneAt": vk_date(t.get("done_at")), "due": vk_date(t.get("due_date")),
            "priority": t.get("priority") or 0, "labels": [str(l["id"]) for l in t.get("labels") or []],
            "position": t.get("position") or 0, "bucket": str(t["bucket_id"]) if t.get("bucket_id") else None, "repeat": repeat,
            "percent": t.get("percent_done") or 0, "identifier": t.get("identifier") or "", "favorite": bool(t.get("is_favorite")),
            "color": t.get("hex_color") or "", "created": t.get("created"), "updated": t.get("updated")}


def vk_projects():
    out = []
    for p in vk("GET", "/projects", query={"is_archived": "false"}) or []:
        if p.get("id", 0) <= 0:
            continue  # saved filters, Favorites: not projects
        views = p.get("views") or []
        kanban = next((v for v in views if v.get("view_kind") == "kanban"), None)
        lst = next((v for v in views if v.get("view_kind") == "list"), None)
        out.append({"id": str(p["id"]), "title": p.get("title") or "", "color": p.get("hex_color") or "", "parent": str(p["parent_project_id"]) if p.get("parent_project_id") else None,
                    "position": p.get("position") or 0, "archived": bool(p.get("is_archived")), "board": str(kanban["id"]) if kanban else None,
                    "list": str(lst["id"]) if lst else None, "doneBucket": str(kanban.get("done_bucket_id")) if kanban and kanban.get("done_bucket_id") else None,
                    "defaultBucket": str(kanban.get("default_bucket_id")) if kanban and kanban.get("default_bucket_id") else None})
    return sorted(out, key=lambda p: (p["position"], p["title"].lower()))


def vk_id(value, what="id"):
    value = str(value or "")
    if not value.isdigit() or not 0 < int(value) < 10 ** 12:
        raise ValueError(f"{what}: a number")
    return int(value)


# ---------------------------------------------------- kept here, meanwhile

def tasks_local():
    try:
        data = json.loads(TASKS_FILE.read_text())
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict) or not isinstance(data.get("projects"), list):
        data = {"projects": [{"id": "l-inbox", "title": "Inbox", "color": "", "position": 0,
                              "buckets": [{"id": "lb-todo", "title": "To-Do", "position": 100}, {"id": "lb-doing", "title": "Doing", "position": 200},
                                          {"id": "lb-done", "title": "Done", "position": 300}], "doneBucket": "lb-done"}],
                "tasks": [], "labels": [], "next": 1}
    return data


def tasks_local_save(data):
    write_private(TASKS_FILE, json.dumps(data, indent=1))


def local_id(data, kind):
    n = data.get("next", 1)
    data["next"] = n + 1
    return f"{kind}{n}"


def local_projects(data):
    return [{"id": p["id"], "title": p["title"], "color": p.get("color", ""), "parent": None, "position": p.get("position", 0), "archived": False,
             "board": "local", "list": "local", "doneBucket": p.get("doneBucket"), "defaultBucket": (p.get("buckets") or [{}])[0].get("id")}
            for p in data["projects"]]


# ------------------------------------------------------------ either way

def tasks_status():
    url, login = vikunja()
    out = {"url": url[:-len("/api/v1")] if url else None, "configured": bool(url and login), "local": True}
    if not url:
        return {**out, "error": "novikunja"}
    if not login:
        return {**out, "error": "nologin"}
    try:
        me = vk("GET", "/user")
        out.update(ok=True, local=False, user=me.get("name") or me.get("username"))
        moved = tasks_move_in()
        if moved:
            out["moved"] = moved
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"vikunja {e.code}"
    except (OSError, ValueError, KeyError) as e:
        out["error"] = f"unreachable ({e})"
    return out


def tasks_connected():
    url, login = vikunja()
    return bool(url and login)


def tasks_move_in():
    """What was kept here while Vikunja wasn't connected: into Vikunja (its
    projects by name, made where they're missing; buckets by name; labels by
    name), then the file put aside. How many tasks moved."""
    with _tasks_lock:
        if not TASKS_FILE.is_file():
            return 0
        data = tasks_local()
        if not data["tasks"] and all(p["id"] == "l-inbox" for p in data["projects"]):
            TASKS_FILE.rename(TASKS_FILE.with_name(f"tasks-moved-{time.strftime('%Y%m%d-%H%M%S')}.json"))
            return 0
        projects = {p["title"].lower(): p for p in vk_projects()}
        labels = {l.get("title", "").lower(): l for l in vk_all("/labels")}
        label_ids = {}
        for l in data.get("labels") or []:
            got = labels.get(l["title"].lower()) or vk("PUT", "/labels", {"title": l["title"], "hex_color": l.get("color", "")})
            label_ids[l["id"]] = got["id"]
        moved = 0
        for lp in data["projects"]:
            tasks = [t for t in data["tasks"] if t["project"] == lp["id"]]
            if not tasks and lp["id"] == "l-inbox":
                continue
            vp = projects.get(lp["title"].lower())
            if not vp:
                vk("PUT", "/projects", {"title": lp["title"], "hex_color": lp.get("color", "")})
                vp = {p["title"].lower(): p for p in vk_projects()}[lp["title"].lower()]
            buckets = {}
            if vp.get("board"):
                have = {b["title"].lower(): b for b in vk("GET", f"/projects/{vp['id']}/views/{vp['board']}/buckets") or []}
                for b in lp.get("buckets") or []:
                    got = have.get(b["title"].lower()) or vk("PUT", f"/projects/{vp['id']}/views/{vp['board']}/buckets", {"title": b["title"]})
                    buckets[b["id"]] = got["id"]
            for t in sorted(tasks, key=lambda t: t.get("position", 0)):
                made = vk("PUT", f"/projects/{vp['id']}/tasks", vk_body({}, t))
                for lid in t.get("labels") or []:
                    if lid in label_ids:
                        vk("PUT", f"/tasks/{made['id']}/labels", {"label_id": label_ids[lid]})
                if t.get("bucket") in buckets and not t.get("done"):
                    vk("POST", f"/projects/{vp['id']}/views/{vp['board']}/buckets/{buckets[t['bucket']]}/tasks", {"task_id": made["id"]})
                moved += 1
                # In Vikunja now: out of the file (stopped halfway, the rest move next time, nothing twice).
                data["tasks"] = [x for x in data["tasks"] if x["id"] != t["id"]]
                tasks_local_save(data)
        TASKS_FILE.rename(TASKS_FILE.with_name(f"tasks-moved-{time.strftime('%Y%m%d-%H%M%S')}.json"))
        return moved


def vk_body(task, f):
    """A Vikunja task (as it is: task) with the page's changes (f) in it."""
    body = dict(task)
    for k in ("labels", "assignees", "attachments", "buckets", "reactions", "related_tasks", "comments", "created_by", "subscription"):
        body.pop(k, None)
    if "title" in f:
        body["title"] = f["title"]
    if "description" in f:
        body["description"] = task_html(f["description"])
    if "done" in f:
        body["done"] = bool(f["done"])
    if "due" in f:
        body["due_date"] = f["due"] or VIKUNJA_NULL
    if "priority" in f:
        body["priority"] = f["priority"]
    if "favorite" in f:
        body["is_favorite"] = bool(f["favorite"])
    if "color" in f:
        body["hex_color"] = f["color"].lstrip("#")
    if "repeat" in f:
        r = f["repeat"] or {}
        kind = r.get("kind")
        body["repeat_mode"] = 1 if kind == "monthly" else (2 if r.get("fromDone") else 0)
        body["repeat_after"] = 0 if kind in (None, "monthly") else REPEATS.get(kind) or int(r.get("days") or 1) * 86400
    return body


def task_fields(f):
    """What the page sent for a task, checked."""
    if not isinstance(f, dict):
        raise ValueError("task: an object")
    out = {}
    if "title" in f:
        if not isinstance(f["title"], str) or not f["title"].strip() or len(f["title"]) > 250:
            raise ValueError("title: up to 250 characters")
        out["title"] = f["title"].strip()
    if "description" in f:
        if not isinstance(f["description"], str) or len(f["description"]) > 50000:
            raise ValueError("description: text")
        out["description"] = f["description"]
    if "done" in f:
        out["done"] = bool(f["done"])
    if "favorite" in f:
        out["favorite"] = bool(f["favorite"])
    if "due" in f:
        if f["due"]:
            try:
                when = datetime.datetime.fromisoformat(str(f["due"]).replace("Z", "+00:00"))
            except ValueError:
                raise ValueError("due: a time")
            if not when.tzinfo:
                raise ValueError("due: a time with its zone")
            out["due"] = when.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        else:
            out["due"] = None
    if "priority" in f:
        if f["priority"] not in (0, 1, 2, 3, 4, 5):
            raise ValueError("priority: 0 to 5")
        out["priority"] = f["priority"]
    if "labels" in f:
        if not isinstance(f["labels"], list) or len(f["labels"]) > 50:
            raise ValueError("labels: a list")
        out["labels"] = [str(x) for x in f["labels"]]
    if "repeat" in f:
        r = f["repeat"]
        if r is not None and (not isinstance(r, dict) or r.get("kind") not in ("daily", "weekly", "monthly", "yearly", "days")):
            raise ValueError("repeat: daily, weekly, monthly, yearly or every so many days")
        if r and r.get("kind") == "days" and not (isinstance(r.get("days"), int) and 1 <= r["days"] <= 3650):
            raise ValueError("repeat: every 1 to 3650 days")
        out["repeat"] = r
    if "color" in f:
        if not re.fullmatch(r"#?([0-9a-fA-F]{6})?", str(f["color"])):
            raise ValueError("color: #rrggbb")
        out["color"] = str(f["color"])
    return out


def tasks_read(what, query):
    """projects, labels, list (a project's), board (its buckets), due (open
    ones due before a day, across projects), search."""
    if not tasks_connected():
        return tasks_read_local(what, query)
    if what == "projects":
        return {"projects": vk_projects()}
    if what == "labels":
        return {"labels": [{"id": str(l["id"]), "title": l.get("title") or "", "color": l.get("hex_color") or ""} for l in vk_all("/labels")]}
    if what in ("list", "board"):
        pid = vk_id(query.get("project", [""])[0], "project")
        project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
        if not project:
            raise KeyError("no such project")
        if what == "board":
            if not project["board"]:
                return {"buckets": []}
            got = vk("GET", f"/projects/{pid}/views/{project['board']}/tasks", query={"per_page": 200}) or []
            return {"buckets": [{"id": str(b["id"]), "title": b.get("title") or "", "position": b.get("position") or 0, "limit": b.get("limit") or 0,
                                 "tasks": [vk_task(t) for t in b.get("tasks") or []]} for b in got]}
        done = query.get("done", ["false"])[0] == "true"
        q = {"filter": f"done = {'true' if done else 'false'}", "sort_by": "done_at" if done else "position", "order_by": "desc" if done else "asc"}
        tasks = vk_all(f"/projects/{pid}/views/{project['list']}/tasks", q, limit=4 if done else 40) if project["list"] else []
        return {"tasks": [vk_task(t) for t in tasks]}
    if what == "due":
        until = query.get("until", [""])[0]
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", until):
            raise ValueError("until: a day")
        tz = query.get("tz", ["UTC"])[0][:64]
        got = vk_all("/tasks", {"filter": f"done = false && due_date < {until}", "filter_timezone": tz, "sort_by": "due_date", "order_by": "asc"}, limit=10)
        return {"tasks": [vk_task(t) for t in got if vk_date(t.get("due_date"))]}
    if what == "search":
        text = query.get("q", [""])[0][:200]
        got = vk_all("/tasks", {"s": text, "filter": "done = false"}, limit=4) if text else []
        return {"tasks": [vk_task(t) for t in got]}
    raise KeyError("not found")


def tasks_read_local(what, query):
    data = tasks_local()
    task = lambda t: {"id": t["id"], "project": t["project"], "title": t["title"], "description": t.get("description", ""), "done": bool(t.get("done")),
                      "doneAt": t.get("doneAt"), "due": t.get("due"), "priority": t.get("priority", 0), "labels": t.get("labels", []),
                      "position": t.get("position", 0), "bucket": t.get("bucket"), "repeat": t.get("repeat"), "percent": 0, "identifier": "",
                      "favorite": bool(t.get("favorite")), "color": t.get("color", ""), "created": t.get("created"), "updated": t.get("updated")}
    if what == "projects":
        return {"projects": local_projects(data)}
    if what == "labels":
        return {"labels": data.get("labels") or []}
    if what in ("list", "board"):
        pid = query.get("project", [""])[0]
        project = next((p for p in data["projects"] if p["id"] == pid), None)
        if not project:
            raise KeyError("no such project")
        tasks = sorted((t for t in data["tasks"] if t["project"] == pid), key=lambda t: t.get("position", 0))
        if what == "board":
            first = (project.get("buckets") or [{}])[0].get("id")
            return {"buckets": [{"id": b["id"], "title": b["title"], "position": b.get("position", 0), "limit": 0,
                                 "tasks": [task(t) for t in tasks if (t.get("bucket") or first) == b["id"]]} for b in project.get("buckets") or []]}
        done = query.get("done", ["false"])[0] == "true"
        shown = [task(t) for t in tasks if bool(t.get("done")) == done]
        if done:
            shown.sort(key=lambda t: t.get("doneAt") or "", reverse=True)
        return {"tasks": shown}
    if what == "due":
        until = query.get("until", [""])[0]
        return {"tasks": sorted((task(t) for t in data["tasks"] if not t.get("done") and t.get("due") and t["due"][:10] < until), key=lambda t: t["due"])}
    if what == "search":
        text = query.get("q", [""])[0].lower()
        return {"tasks": [task(t) for t in data["tasks"] if text and not t.get("done") and text in t["title"].lower()]}
    raise KeyError("not found")


def tasks_write(body):
    """A change: task-create, task-update, task-delete, task-move (to a
    bucket, a place), project-create/update/delete, bucket-create/update/
    delete, label-create."""
    action = body.get("action")
    if not isinstance(action, str):
        raise ValueError("action")
    if not tasks_connected():
        with _tasks_lock:
            data = tasks_local()
            out = tasks_write_local(data, action, body)
            tasks_local_save(data)
            return out
    if action == "task-create":
        pid = vk_id(body.get("project"), "project")
        f = task_fields(body.get("task") or {})
        if "title" not in f:
            raise ValueError("title")
        made = vk("PUT", f"/projects/{pid}/tasks", vk_body({}, f))
        for lid in f.get("labels") or []:
            vk("PUT", f"/tasks/{made['id']}/labels", {"label_id": vk_id(lid, "label")})
        if body.get("bucket"):
            project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
            if project and project["board"]:
                vk("POST", f"/projects/{pid}/views/{project['board']}/buckets/{vk_id(body['bucket'], 'bucket')}/tasks", {"task_id": made["id"]})
        return {"task": vk_task(vk("GET", f"/tasks/{made['id']}"))}
    if action == "task-update":
        tid = vk_id(body.get("id"), "task")
        f = task_fields(body.get("task") or {})
        current = vk("GET", f"/tasks/{tid}")
        if body.get("project") and str(body["project"]) != str(current.get("project_id")):
            current["project_id"] = vk_id(body["project"], "project")
        changed = vk("POST", f"/tasks/{tid}", vk_body(current, f))
        if "labels" in f:
            have = {str(l["id"]) for l in current.get("labels") or []}
            want = set(f["labels"])
            for lid in want - have:
                vk("PUT", f"/tasks/{tid}/labels", {"label_id": vk_id(lid, "label")})
            for lid in have - want:
                vk("DELETE", f"/tasks/{tid}/labels/{vk_id(lid, 'label')}")
        return {"task": vk_task(vk("GET", f"/tasks/{tid}") if "labels" in f else changed)}
    if action == "task-delete":
        vk("DELETE", f"/tasks/{vk_id(body.get('id'), 'task')}")
        return {"ok": True}
    if action == "task-move":
        tid = vk_id(body.get("id"), "task")
        pid = vk_id(body.get("project"), "project")
        project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
        if not project or not project["board"]:
            raise KeyError("no such project")
        if body.get("bucket"):
            vk("POST", f"/projects/{pid}/views/{project['board']}/buckets/{vk_id(body['bucket'], 'bucket')}/tasks", {"task_id": tid})
        if body.get("position") is not None:
            view = project["board"] if body.get("view") == "board" else project["list"]
            vk("POST", f"/tasks/{tid}/position", {"task_id": tid, "project_view_id": vk_id(view, "view"), "position": float(body["position"])})
        return {"task": vk_task(vk("GET", f"/tasks/{tid}"))}
    if action in ("project-create", "project-update"):
        title = str(body.get("title") or "").strip()[:250]
        if action == "project-create":
            if not title:
                raise ValueError("title")
            made = vk("PUT", "/projects", {"title": title, "hex_color": str(body.get("color") or "").lstrip("#")})
            return {"project": next((p for p in vk_projects() if p["id"] == str(made["id"])), None)}
        pid = vk_id(body.get("id"), "project")
        current = vk("GET", f"/projects/{pid}")
        current.pop("views", None)
        if title:
            current["title"] = title
        if "color" in body:
            current["hex_color"] = str(body["color"] or "").lstrip("#")
        if "archived" in body:
            current["is_archived"] = bool(body["archived"])
        vk("POST", f"/projects/{pid}", current)
        return {"ok": True}
    if action == "project-delete":
        vk("DELETE", f"/projects/{vk_id(body.get('id'), 'project')}")
        return {"ok": True}
    if action in ("bucket-create", "bucket-update", "bucket-delete"):
        pid = vk_id(body.get("project"), "project")
        project = next((p for p in vk_projects() if p["id"] == str(pid)), None)
        if not project or not project["board"]:
            raise KeyError("no such project")
        base = f"/projects/{pid}/views/{project['board']}/buckets"
        if action == "bucket-create":
            title = str(body.get("title") or "").strip()[:250]
            if not title:
                raise ValueError("title")
            return {"bucket": vk("PUT", base, {"title": title})}
        bid = vk_id(body.get("id"), "bucket")
        if action == "bucket-delete":
            vk("DELETE", f"{base}/{bid}")
            return {"ok": True}
        current = next((b for b in vk("GET", base) or [] if b["id"] == bid), None)
        if not current:
            raise KeyError("no such bucket")
        current.pop("tasks", None)
        if body.get("title"):
            current["title"] = str(body["title"]).strip()[:250]
        if "limit" in body:
            current["limit"] = max(0, int(body["limit"] or 0))
        vk("POST", f"{base}/{bid}", current)
        return {"ok": True}
    if action == "label-create":
        title = str(body.get("title") or "").strip()[:250]
        if not title:
            raise ValueError("title")
        made = vk("PUT", "/labels", {"title": title, "hex_color": str(body.get("color") or "").lstrip("#")})
        return {"label": {"id": str(made["id"]), "title": made.get("title"), "color": made.get("hex_color") or ""}}
    raise ValueError("action: not one Tasks knows")


def task_next_due(due, repeat):
    """When a repeating task is due next: a day, a week, a month, a year or
    so many days on (from its due date; from now, if it repeats from when it's done)."""
    when = datetime.datetime.fromisoformat(due.replace("Z", "+00:00"))
    now = datetime.datetime.now(datetime.timezone.utc)
    base = max(when, now) if repeat.get("fromDone") else when
    if repeat.get("fromDone"):
        base = now.replace(hour=when.hour, minute=when.minute, second=0)
    kind = repeat.get("kind")
    if kind == "monthly":
        m = base.month % 12 + 1
        y = base.year + (base.month == 12)
        nxt = base.replace(year=y, month=m, day=min(base.day, calendar.monthrange(y, m)[1]))
    else:
        nxt = base + datetime.timedelta(seconds=REPEATS.get(kind) or int(repeat.get("days") or 1) * 86400)
    while not repeat.get("fromDone") and nxt <= now - datetime.timedelta(days=1) and kind != "monthly":
        nxt += datetime.timedelta(seconds=REPEATS.get(kind) or int(repeat.get("days") or 1) * 86400)
    return nxt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tasks_write_local(data, action, body):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    find = lambda kind, i: next((x for x in data[kind] if x["id"] == str(i)), None)
    if action == "task-create":
        project = find("projects", body.get("project"))
        f = task_fields(body.get("task") or {})
        if not project or "title" not in f:
            raise ValueError("project, title")
        same = [t for t in data["tasks"] if t["project"] == project["id"]]
        t = {"id": local_id(data, "lt"), "project": project["id"], "created": now, "updated": now,
             "position": (max((x.get("position", 0) for x in same), default=0) + 65536),
             "bucket": body.get("bucket") or (project.get("buckets") or [{}])[0].get("id"), **f}
        if t.get("done"):
            t["doneAt"] = now
            t["bucket"] = project.get("doneBucket") or t["bucket"]
        data["tasks"].append(t)
        return {"task": t}
    if action == "task-update":
        t = find("tasks", body.get("id"))
        if not t:
            raise KeyError("no such task")
        f = task_fields(body.get("task") or {})
        project = find("projects", body.get("project") or t["project"]) or find("projects", t["project"])
        repeat = f.get("repeat", t.get("repeat"))
        if f.get("done") and not t.get("done") and repeat and (f.get("due", t.get("due"))):
            # Done, and it repeats: due again (from its due date, or from now), as Vikunja does.
            f = {**f, "done": False, "due": task_next_due(f.get("due", t.get("due")), repeat)}
        if f.get("done") and not t.get("done"):
            t["doneAt"] = now
            if project.get("doneBucket"):
                t["bucket"] = project["doneBucket"]
        elif "done" in f and not f["done"] and t.get("done"):
            t["doneAt"] = None
            if t.get("bucket") == project.get("doneBucket"):
                t["bucket"] = (project.get("buckets") or [{}])[0].get("id")
        if project["id"] != t["project"]:
            t["project"], t["bucket"] = project["id"], (project.get("buckets") or [{}])[0].get("id")
        t.update(f, updated=now)
        return {"task": t}
    if action == "task-delete":
        data["tasks"] = [t for t in data["tasks"] if t["id"] != str(body.get("id"))]
        return {"ok": True}
    if action == "task-move":
        t = find("tasks", body.get("id"))
        if not t:
            raise KeyError("no such task")
        project = find("projects", t["project"])
        if body.get("bucket"):
            t["bucket"] = str(body["bucket"])
            done = t["bucket"] == project.get("doneBucket")
            if done != bool(t.get("done")):
                t["done"], t["doneAt"] = done, now if done else None
        if body.get("position") is not None:
            t["position"] = float(body["position"])
        t["updated"] = now
        return {"task": t}
    if action == "project-create":
        title = str(body.get("title") or "").strip()[:250]
        if not title:
            raise ValueError("title")
        p = {"id": local_id(data, "lp"), "title": title, "color": str(body.get("color") or ""), "position": len(data["projects"]),
             "buckets": [{"id": local_id(data, "lb"), "title": t, "position": (i + 1) * 100} for i, t in enumerate(("To-Do", "Doing", "Done"))]}
        p["doneBucket"] = p["buckets"][-1]["id"]
        data["projects"].append(p)
        return {"project": local_projects({"projects": [p]})[0]}
    if action == "project-update":
        p = find("projects", body.get("id"))
        if not p:
            raise KeyError("no such project")
        if body.get("title"):
            p["title"] = str(body["title"]).strip()[:250]
        if "color" in body:
            p["color"] = str(body["color"] or "")
        return {"ok": True}
    if action == "project-delete":
        if len(data["projects"]) <= 1:
            raise ValueError("the last project stays")
        pid = str(body.get("id"))
        data["projects"] = [p for p in data["projects"] if p["id"] != pid]
        data["tasks"] = [t for t in data["tasks"] if t["project"] != pid]
        return {"ok": True}
    if action in ("bucket-create", "bucket-update", "bucket-delete"):
        p = find("projects", body.get("project"))
        if not p:
            raise KeyError("no such project")
        if action == "bucket-create":
            title = str(body.get("title") or "").strip()[:250]
            if not title:
                raise ValueError("title")
            b = {"id": local_id(data, "lb"), "title": title, "position": max((x.get("position", 0) for x in p["buckets"]), default=0) + 100}
            p["buckets"].append(b)
            return {"bucket": b}
        b = next((x for x in p["buckets"] if x["id"] == str(body.get("id"))), None)
        if not b:
            raise KeyError("no such bucket")
        if action == "bucket-delete":
            if len(p["buckets"]) <= 1:
                raise ValueError("the last bucket stays")
            p["buckets"].remove(b)
            for t in data["tasks"]:
                if t.get("bucket") == b["id"]:
                    t["bucket"] = p["buckets"][0]["id"]
            if p.get("doneBucket") == b["id"]:
                p["doneBucket"] = None
            return {"ok": True}
        if body.get("title"):
            b["title"] = str(body["title"]).strip()[:250]
        return {"ok": True}
    if action == "label-create":
        title = str(body.get("title") or "").strip()[:250]
        if not title:
            raise ValueError("title")
        label = {"id": local_id(data, "ll"), "title": title, "color": str(body.get("color") or "")}
        data.setdefault("labels", []).append(label)
        return {"label": label}
    raise ValueError("action: not one Tasks knows")


# --------------------------------------------- without Immich, Paperless

# Gallery and Documents before they're connected (or while Immich or
# Paperless is off): the files themselves, from their folders in your
# storage. Immich's library is by day (library/<you>/<year>/<day>/), so
# that's each photo's day; Paperless's are numbers, with its thumbnails and
# searchable PDFs beside them. Kept, and looked over again (in the
# background) when it's over five minutes old.
GALLERY_SHOWN = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".bmp"}
GALLERY_HEIC = {".heic", ".heif"}
GALLERY_VIDEO = {".mp4", ".mov", ".webm", ".m4v", ".3gp", ".mkv"}
DOCUMENT_SUFFIXES = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".tif", ".tiff", ".txt", ".md", ".rtf", ".csv", ".doc", ".docx",
                     ".odt", ".ods", ".odp", ".xls", ".xlsx", ".ppt", ".pptx", ".epub", ".eml", ".html"}
_local_lists = {}
_local_lock = threading.Lock()


def media_root(key, default):
    """(its path in adlerOS, its real folder or None) for a folder setting (GALLERY_DIR…)."""
    rel = install_setting(key, default).strip("/")
    place, real = locate(f"/user/{rel}")
    return (place_path(place, real), real) if real and real.is_dir() else (f"/user/{rel}", None)


def local_cached(key, make):
    """make()'s answer, kept: when it's over five minutes old, the old one
    straight away while a new one is made (a big library takes a while)."""
    def remake():
        try:
            data = make()
        except Exception as e:  # a bad folder never stops the server
            print(f"{key}: couldn't look round ({e})", file=sys.stderr, flush=True)
            data = None
        with _local_lock:
            old = _local_lists.get(key)
            _local_lists[key] = (time.time(), data if data is not None else (old[1] if old else None), False)
        return data
    with _local_lock:
        hit = _local_lists.get(key)
        if hit and hit[1] is not None:
            if time.time() - hit[0] > 300 and not hit[2]:
                _local_lists[key] = (hit[0], hit[1], True)
                threading.Thread(target=remake, name=key, daemon=True).start()
            return hit[1]
    return remake() or {"dir": None, "found": False, "items": []}


def gallery_local():
    virtual, top = media_root("GALLERY_DIR", "Gallery")
    if not top:
        return {"dir": virtual, "found": False, "items": []}

    def make():
        immich_layout = (top / "library").is_dir() or (top / "upload").is_dir()
        roots = [top / "library", top / "upload"] if immich_layout else [top]
        items = []
        for root in roots:
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != TRASH]
                day = re.search(r"(\d{4}-\d{2}-\d{2})$", dirpath)
                for name in filenames:
                    suffix = os.path.splitext(name)[1].lower()
                    kind = "image" if suffix in GALLERY_SHOWN else "heic" if suffix in GALLERY_HEIC else "video" if suffix in GALLERY_VIDEO else None
                    if not kind or name.startswith("."):
                        continue
                    real = os.path.join(dirpath, name)
                    try:
                        st = os.stat(real)
                    except OSError:
                        continue
                    items.append({"path": f"{virtual}/{os.path.relpath(real, top)}", "name": name, "kind": kind, "size": st.st_size,
                                  "date": day.group(1) if day else time.strftime("%Y-%m-%d", time.localtime(st.st_mtime))})
                if len(items) > 200000:
                    break
        items.sort(key=lambda x: (x["date"], x["name"]), reverse=True)
        return {"dir": virtual, "found": True, "immich": immich_layout, "items": items}
    return local_cached("gallery", make)


def documents_local():
    virtual, top = media_root("DOCUMENTS_DIR", "Documents")
    if not top:
        return {"dir": virtual, "found": False, "items": []}

    def make():
        media = top / "documents"
        paperless_layout = (media / "originals").is_dir()
        root = media / "originals" if paperless_layout else top
        items = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != TRASH]
            for name in filenames:
                stem, suffix = os.path.splitext(name)
                if name.startswith(".") or suffix.lower() not in DOCUMENT_SUFFIXES:
                    continue
                real = os.path.join(dirpath, name)
                try:
                    st = os.stat(real)
                except OSError:
                    continue
                rel = os.path.relpath(real, top)
                item = {"path": f"{virtual}/{rel}", "name": name, "suffix": suffix.lower().lstrip("."), "size": st.st_size, "mtime": st.st_mtime}
                if paperless_layout:
                    # Paperless's own: its number, its thumbnail, its searchable PDF.
                    inner = os.path.relpath(real, media / "originals")
                    if stem.isdigit():
                        item["number"] = int(stem)
                        if (media / "thumbnails" / f"{stem}.webp").is_file():
                            item["thumb"] = f"{virtual}/documents/thumbnails/{stem}.webp"
                    archive = media / "archive" / (os.path.splitext(inner)[0] + ".pdf")
                    if archive.is_file():
                        item["archive"] = f"{virtual}/documents/archive/{os.path.splitext(inner)[0]}.pdf"
                items.append(item)
                if len(items) > 50000:
                    break
        items.sort(key=lambda x: -x["mtime"])
        return {"dir": virtual, "found": True, "paperless": paperless_layout, "items": items}
    return local_cached("documents", make)


def exif_thumbnail(real):
    """The small JPEG most cameras keep in a photo's EXIF, turned the way the
    photo is (its own EXIF orientation, put on it), or None."""
    with open(real, "rb") as f:
        data = f.read(160 * 1024)
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 4 <= len(data) and data[i] == 0xFF:
        marker, size = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
            tiff = data[i + 10:i + 2 + size]
            bo = "<" if tiff[:2] == b"II" else ">"
            u16 = lambda at: struct.unpack(bo + "H", tiff[at:at + 2])[0]  # noqa: E731
            u32 = lambda at: struct.unpack(bo + "I", tiff[at:at + 4])[0]  # noqa: E731
            ifd0 = u32(4)
            orientation = 1
            for k in range(u16(ifd0)):
                at = ifd0 + 2 + 12 * k
                if u16(at) == 0x0112:
                    orientation = u16(at + 8)
            ifd1 = u32(ifd0 + 2 + 12 * u16(ifd0))
            if not ifd1 or ifd1 + 2 > len(tiff):
                return None
            off = length = None
            for k in range(u16(ifd1)):
                at = ifd1 + 2 + 12 * k
                if u16(at) == 0x0201:
                    off = u32(at + 8)
                elif u16(at) == 0x0202:
                    length = u32(at + 8)
            thumb = tiff[off:off + length] if off and length and off + length <= len(tiff) else b""
            if thumb[:2] != b"\xff\xd8":
                return None
            if orientation in range(2, 9):
                # A tiny EXIF of its own, with only the orientation: the browser turns it.
                ifd = b"MM\x00\x2a\x00\x00\x00\x08\x00\x01" + b"\x01\x12\x00\x03\x00\x00\x00\x01" + struct.pack(">H", orientation) + b"\x00\x00\x00\x00\x00\x00"
                app1 = b"Exif\x00\x00" + ifd
                thumb = b"\xff\xd8\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1 + thumb[2:]
            return thumb
        if marker == 0xDA:
            return None
        i += 2 + size
    return None


def locate(path, must_exist=True):
    """(place, real path) for '/user/Documents/a.txt', else (None, None). '..'
    and links that lead out of their place are refused."""
    if not isinstance(path, str) or "\x00" in path or len(path) > 4096:
        return None, None
    parts = [p for p in path.split("/") if p not in ("", ".")]
    if not parts or ".." in parts or parts[0] not in PLACES or not place_on(parts[0]):
        return None, None
    place, rest = parts[0], parts[1:]
    for _ in PLACES:  # Root/storage/Desktop: one hop per place at most
        hop = next(((other, p) for other, p in nested(place) if rest[:len(p)] == p), None)
        if not hop:
            break
        place, rest = hop[0], rest[len(hop[1]):]
    top = PLACES[place].resolve()
    try:
        real = top.joinpath(*rest).resolve(strict=must_exist)
    except (OSError, RuntimeError):
        return None, None
    return (place, real) if real == top or real.is_relative_to(top) else (None, None)


def place_path(place, real):
    rel = real.relative_to(PLACES[place].resolve())
    return f"/{place}" + ("" if str(rel) == "." else f"/{rel}")


def is_top(place, real):
    return real == PLACES[place].resolve()


def is_kept(place, real):
    """A place itself, or a folder at Root's top (the homelab's backup/,
    containers/, dev/, beside mailbox/ and storage/): opened, never deleted,
    renamed or moved, whatever mode you're in."""
    if is_top(place, real):
        return True
    try:
        return place == "root" and real.parent == PLACES["root"].resolve() and real.is_dir() and not real.is_symlink()
    except OSError:
        return False


def root_writes(sid):
    """Whether Root may change now: this login's admin mode, and the machine
    allows it."""
    return admin_on(sid) and terminal_enabled()


def good_name(name):
    return (isinstance(name, str) and 0 < len(name) <= 255 and "/" not in name and "\x00" not in name
            and name not in (".", "..", TRASH) and name.isprintable())


def file_kind(path, is_dir):
    if is_dir:
        return "folder"
    suffix = path.suffix.lower()
    if suffix in TEXT_SUFFIXES or path.name in ("Dockerfile", "Makefile", ".gitignore", "README", ".env", ".stignore"):
        return "text"
    return next((k for k, sufs in KINDS.items() if suffix in sufs), "file")


def list_folder(place, real):
    entries = []
    top = PLACES[place].resolve()
    here = real.relative_to(top)
    inner = {"/".join(parts): other for other, parts in nested(place)}
    for child in real.iterdir():
        if real == top and child.name == TRASH:
            continue
        try:
            st = child.stat()
            is_dir = child.is_dir()
        except OSError:
            continue  # a broken link
        link = child.is_symlink()
        # A link that leads out of its place is shown, but can't be opened.
        outside = link and not child.resolve().is_relative_to(top)
        entry = {"name": child.name, "dir": is_dir, "size": None if is_dir else st.st_size,
                 "mtime": st.st_mtime, "kind": file_kind(child, is_dir), "link": link, "outside": outside}
        other = inner.get(str(here / child.name) if str(here) != "." else child.name)
        if other and is_dir and not link:
            entry["place"] = other  # Root's mailbox/: opening it opens the Desktop
        elif place == "root" and real == top and is_dir and not link:
            entry["kept"] = True  # Root's backup/, containers/, dev/: opened, never changed
        entries.append(entry)
    entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
    return entries


# Already squeezed (pictures, sound, video, archives): packed fast, not hard.
ZIP_SQUEEZED = {".zip", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".zst", ".jpg", ".jpeg", ".png", ".gif",
                ".webp", ".heic", ".avif", ".mp3", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".mp4", ".m4v",
                ".mkv", ".mov", ".webm", ".avi", ".pdf", ".epub", ".docx", ".xlsx", ".pptx", ".odt", ".woff2"}


def zip_members(place, folder):
    """(name in the zip, real path) for a folder and everything in it, the
    folder's own name first. Left out: links to folders, links that lead out
    of the place, anything that isn't a plain file (a pipe would never end),
    and the place's Trash."""
    top = PLACES[place].resolve()
    for dirpath, dirnames, filenames in os.walk(folder):
        here = Path(dirpath)
        dirnames[:] = sorted(d for d in dirnames
                             if not (here / d).is_symlink() and not (here == top and d == TRASH))
        rel = here.relative_to(folder)
        arc = folder.name if str(rel) == "." else f"{folder.name}/{rel.as_posix()}"
        yield arc + "/", here
        for name in sorted(filenames):
            real = here / name
            try:
                if real.is_symlink() and not real.resolve(strict=True).is_relative_to(top):
                    continue
                if not real.is_file():
                    continue
            except (OSError, RuntimeError):
                continue
            yield f"{arc}/{name}", real


# Copy share link (My Computer): a link that anyone adlerOS answers at all
# (ADLEROS_NETWORKS: your tailnet) can download a file with, no password,
# for a day, a week or a month, or until it's stopped. It names the file by
# its place path, found again at each download, so moving or deleting the
# file ends it. The page makes the link's code (the copy has to happen on
# the click itself: Safari allows no wait for the server first); this keeps it.
SHARES = DATA / "share-links.json"
SHARE_DAYS = (1, 7, 30)
SHARE_MAX = 500
SHARE_TOKEN = re.compile(r"[A-Za-z0-9_-]{22,64}")
_shares_lock = threading.Lock()


def shares():
    """The links still running: {token: {"path", "until"}}."""
    try:
        got = json.loads(SHARES.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(got, dict):
        return {}
    now = time.time()
    return {t: s for t, s in got.items() if isinstance(s, dict) and isinstance(s.get("path"), str)
            and isinstance(s.get("until"), (int, float)) and s["until"] > now}


def share_paths():
    """{place path: when its last link runs out}, for the Files listing."""
    found = {}
    for link in shares().values():
        found[link["path"]] = max(found.get(link["path"], 0), link["until"])
    return found


def share_file(token):
    """The file a running link is for, else None."""
    link = shares().get(token)
    if not link:
        return None
    _, real = locate(link["path"])
    return real if real and real.is_file() else None


def unique_name(folder, name):
    """name, or 'name (2).ext' if that's taken."""
    candidate, n = folder / name, 2
    stem, suffix = Path(name).stem, Path(name).suffix
    while candidate.exists() or candidate.is_symlink():
        candidate = folder / f"{stem} ({n}){suffix}"
        n += 1
    return candidate


def to_trash(place, real):
    """Into the place's Trash, with where it came from."""
    slot = PLACES[place] / TRASH / f"{int(time.time() * 1000)}-{secrets.token_hex(3)}"
    slot.mkdir(parents=True)
    (slot / "meta.json").write_text(json.dumps({"from": place_path(place, real), "deleted": time.time()}))
    shutil.move(str(real), str(slot / real.name))


def trash_items():
    items = []
    for place in WRITABLE:
        trash = PLACES[place] / TRASH
        if not place_on(place) or not trash.is_dir():
            continue
        for entry in trash.iterdir():
            try:
                meta = json.loads((entry / "meta.json").read_text())
                inside = next(p for p in entry.iterdir() if p.name != "meta.json")
            except (OSError, ValueError, StopIteration):
                continue
            origin = meta.get("from", "")
            if not any(origin == f"/{p}" or origin.startswith(f"/{p}/") for p in PLACES):
                origin = "/user" + origin  # from before there were places
            items.append({"id": f"{place}/{entry.name}", "name": inside.name, "from": origin,
                          "deleted": meta.get("deleted", 0), "dir": inside.is_dir()})
    return sorted(items, key=lambda i: -i["deleted"])


def trash_slot(item_id):
    """(place, slot folder) for a Trash item's id, else (None, None)."""
    match = re.fullmatch(r"(desktop|user)/(\d+-[0-9a-f]{6})", str(item_id))
    if not match or not place_on(match[1]):
        return None, None
    slot = PLACES[match[1]] / TRASH / match[2]
    return (match[1], slot) if slot.is_dir() and not slot.is_symlink() else (None, None)


# Copies and moves between places take a while: they run as tasks, with
# progress, while the page carries on.
TASKS = {}
_tasks_lock = threading.Lock()


def start_task(label, work):
    task = {"id": secrets.token_hex(8), "label": label, "done": 0, "total": 0, "status": "running",
            "error": None, "started": time.time()}
    with _tasks_lock:
        for old in [k for k, t in TASKS.items() if t["status"] != "running" and time.time() - t["started"] > 600]:
            del TASKS[old]
        TASKS[task["id"]] = task

    def run():
        try:
            work(task)
            task["status"] = "done"
        except OSError as e:
            task["status"], task["error"] = "failed", e.strerror or str(e)
        except Exception as e:  # noqa: BLE001 (it's reported, not swallowed)
            task["status"], task["error"] = "failed", str(e)
    threading.Thread(target=run, daemon=True).start()
    return task


def tree_size(path):
    if path.is_symlink() or not path.is_dir():
        return path.lstat().st_size
    total = 0
    for folder, _, names in os.walk(path):
        for name in names:
            try:
                total += os.lstat(os.path.join(folder, name)).st_size
            except OSError:
                pass
    return total


def copy_item(src, dst, task):
    """src to dst (which mustn't exist), counting bytes into the task. Links
    are copied as links, never followed."""
    if src.is_symlink():
        os.symlink(os.readlink(src), dst)
    elif src.is_dir():
        dst.mkdir()
        for child in src.iterdir():
            copy_item(child, dst / child.name, task)
        shutil.copystat(src, dst)
    else:
        with open(src, "rb") as a, open(dst, "xb") as b:
            while chunk := a.read(1024 * 1024):
                b.write(chunk)
                task["done"] += len(chunk)
        shutil.copystat(src, dst)


def remove_item(path):
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def transfer(sources, folder, copy):
    """Copy or move [(place, path)] into folder; a task. A move inside one
    place is a rename, done at once (None)."""
    if not copy:
        try:
            for _, src in sources:
                os.rename(src, unique_name(folder, src.name))
            return None
        except OSError:
            pass  # another disk: copy, then delete
    names = [src.name for _, src in sources]
    label = (f"{'Copying' if copy else 'Moving'} {names[0]}" if len(names) == 1
             else f"{'Copying' if copy else 'Moving'} {len(names)} items")

    def work(task):
        task["total"] = sum(tree_size(src) for _, src in sources if src.exists() or src.is_symlink())
        for _, src in sources:
            if not (src.exists() or src.is_symlink()):
                continue  # moved already, by the rename above
            target = unique_name(folder, src.name)
            try:
                copy_item(src, target, task)
            except BaseException:
                if target.exists() or target.is_symlink():
                    remove_item(target)
                raise
            if not copy:
                remove_item(src)
    return start_task(label, work)


def root_request(op, **details):
    """Queues a change in Root for the helper: the details in a file of their
    own (paths and text don't fit an action's parameters), its name the
    action's one parameter."""
    token = secrets.token_hex(16)
    FILE_REQUESTS.mkdir(parents=True, exist_ok=True)
    write_private(FILE_REQUESTS / f"{token}.json", json.dumps({"op": op, "created": time.time(), **details}))
    actions = load_actions()
    if "files-root" not in actions:
        return None, "this adlerOS's helper can't change Root"
    job, busy = queue_action("files-root", {"request": token}, actions)
    if busy:
        (FILE_REQUESTS / f"{token}.json").unlink(missing_ok=True)
        return None, f"the helper is busy ({busy.get('label', 'something else')}); try again when it's done"
    return job, None


# ----------------------------------------------------------- notifications

KEEP_NOTIFICATIONS = 100
WATCH_SECONDS = 60
_notes_lock = threading.Lock()
# Jobs worth telling you about when they finish (all of them when they fail).
NOTIFY_DONE = {"backup": "Backup finished", "update": "Homelab updated", "apply-config": "Settings applied",
               "app-install": "Installed", "app-update": "Updated",
               "maint-all": "Maintenance finished", "maint-all-volumes": "Maintenance finished", "maint-backup": "Backup finished",
               "maint-notes-backup": "Notes backed up",
               "maint-system-update": "System updated", "maint-system-cleanup": "System cleaned up",
               "maint-container-update": "Containers updated", "maint-container-cleanup": "Containers cleaned up",
               "maint-container-cleanup-volumes": "Containers cleaned up"}


def load_notifications():
    try:
        items = json.loads(NOTIFICATIONS_FILE.read_text()).get("items", [])
    except (OSError, ValueError, AttributeError):
        return []
    return [n for n in items if isinstance(n, dict)]


def notify(kind, title, body="", open_target=""):
    """Add a notification: kind is offline, online, job-done, job-failed, disk,
    heat or updates; open_target what clicking it opens (as in widgets)."""
    with _notes_lock:
        items = load_notifications()
        items.append({"id": secrets.token_hex(6), "time": int(time.time()), "kind": kind, "title": title,
                      "body": body, "open": open_target, "read": False})
        write_private(NOTIFICATIONS_FILE, json.dumps({"items": items[-KEEP_NOTIFICATIONS:]}))


def update_notifications(change, ids=None):
    """"read" (all of them), "clear" (all, or just these ids: one, or a stack)."""
    with _notes_lock:
        items = load_notifications()
        if change == "clear":
            items = [n for n in items if ids is not None and n.get("id") not in ids]
        else:
            for n in items:
                n["read"] = True
        write_private(NOTIFICATIONS_FILE, json.dumps({"items": items}))


class Watcher:
    """Every WATCH_SECONDS: apps that stop or start answering, jobs that end,
    a filling disk, a hot CPU, new updates from Cup. Runs in its own thread."""

    def __init__(self):
        self.down = {}  # app id -> consecutive failed checks
        self.told_down = set()
        self.started = time.time()
        self.seen_jobs = set()
        self.last = {"disk": 0, "heat": 0, "updates": 0}
        self.update_count = None

    def apps(self):
        apps = installed_apps()
        status = app_status(apps)
        for app in apps:
            if status[app["id"]]:
                self.down[app["id"]] = 0
                if app["id"] in self.told_down:
                    self.told_down.discard(app["id"])
                    notify("online", f"{app['name']} is back", "It's answering again.", "app-store")
                continue
            self.down[app["id"]] = self.down.get(app["id"], 0) + 1
            # Twice in a row, so a restart doesn't count.
            if self.down[app["id"]] == 2 and app["id"] not in self.told_down:
                self.told_down.add(app["id"])
                notify("offline", f"{app['name']} is offline", "It stopped answering. The App Store shows its logs.", "app-store")

    def jobs(self):
        actions = load_actions()
        files = list(JOBS.glob("*.json")) if JOBS.is_dir() else []
        self.seen_jobs &= {f.stem for f in files}  # the helper prunes old jobs; so do we
        for f in files:
            if f.stem in self.seen_jobs:
                continue
            job = read_job(f.stem)
            if not job or job.get("status") not in ("done", "failed"):
                continue
            self.seen_jobs.add(f.stem)
            try:
                if f.stat().st_mtime < self.started:
                    continue  # finished before adlerOS started: old news
            except OSError:
                continue
            name = job.get("action")
            if actions.get(name, {}).get("quiet"):
                continue
            app = (job.get("params") or {}).get("app")
            what = next((a["name"] for a in installed_apps() + available_apps() if a["id"] == app), app) if app else ""
            label = job.get("label") or name
            if job["status"] == "failed":
                # The helper's last words say why better than an exit code does.
                why = next((l for l in reversed(job.get("log") or []) if l.strip() and not l.startswith("$ ")), "") or job.get("error") or ""
                notify("job-failed", f"{label}{f': {what}' if what else ''} didn't work", why[:200], "settings" if not app else "app-store")
            elif name in NOTIFY_DONE:
                notify("job-done", f"{NOTIFY_DONE[name]}{f': {what}' if what else ''}", "",
                       "settings:backup" if name == "backup" else "settings:maintenance" if name.startswith("maint-") else "app-store" if app else "settings")

    def machine(self):
        info = device_info()
        now = time.time()
        disk = info.get("disk")
        if disk and disk["total"] and disk["used"] / disk["total"] >= 0.9 and now - self.last["disk"] > 86400:
            self.last["disk"] = now
            notify("disk", f"Storage is {round(100 * disk['used'] / disk['total'])}% full",
                   "Live Usage shows what's using it.", "live-usage")
        temp = info.get("temperature")
        if temp is not None and temp >= 80 and now - self.last["heat"] > 3600:
            self.last["heat"] = now
            notify("heat", f"Running hot: {round(temp)}°C", "Check the fan or the airflow around the machine.", "live-usage")

    def updates(self):
        now = time.time()
        if now - self.last["updates"] < 6 * 3600:
            return
        self.last["updates"] = now
        images = image_updates()
        if images is None:
            return
        if self.update_count is not None and len(images) > self.update_count:
            notify("updates", f"{len(images)} images have updates", "Cup found newer versions. Update apps from the App Store.", "app-store")
        self.update_count = len(images)

    def run(self):
        while True:
            for check in (self.apps, self.jobs, self.machine, self.updates):
                try:
                    check()
                except Exception as e:  # one bad check mustn't stop the others
                    print(f"watcher: {check.__name__}: {e!r}", flush=True)
            time.sleep(WATCH_SECONDS)


# ------------------------------------------------------------------ server

def trusted_proxies():
    """Who may tell adlerOS a visitor's real address and scheme (X-Real-IP,
    X-Forwarded-Proto): this machine (its own Tailscale address too, which a
    homelab's nginx comes from), and ADLEROS_TRUSTED_PROXIES (addresses or
    networks, comma-separated: your reverse proxy's, e.g. its Docker network)."""
    found = []
    for item in ["127.0.0.1", "::1", local_address(), *os.environ.get("ADLEROS_TRUSTED_PROXIES", "").replace(" ", ",").split(",")]:
        try:
            found.append(ipaddress.ip_network(item.strip(), strict=False))
        except ValueError:
            continue
    return found


TRUSTED_PROXIES = trusted_proxies()

TAILNET = ("100.64.0.0/10", "fd7a:115c:a1e0::/48")


def allowed_networks():
    """Who may use adlerOS (ADLEROS_NETWORKS): "tailscale" (your tailnet),
    addresses or networks, comma-separated; "anyone" or empty: whoever can
    reach this machine. This machine itself always may. Through a trusted
    proxy, it's the visitor it names that counts."""
    items = [i.strip().lower() for i in os.environ.get("ADLEROS_NETWORKS", "").replace(" ", ",").split(",") if i.strip()]
    if not items or "anyone" in items:
        return None
    found = [ipaddress.ip_network("127.0.0.0/8"), ipaddress.ip_network("::1/128")]
    try:
        found.append(ipaddress.ip_network(local_address()))  # its own address, as its health check asks
    except ValueError:
        pass  # a name, not an address
    for item in items:
        try:
            found += [ipaddress.ip_network(n) for n in TAILNET] if item == "tailscale" else [ipaddress.ip_network(item, strict=False)]
        except ValueError:
            print(f"ADLEROS_NETWORKS: {item!r} isn't an address or a network; skipped", file=sys.stderr, flush=True)
    return found


ALLOWED_NETWORKS = allowed_networks()
_refused = {}


def note_refused(address, via_proxy=False):
    """Logged once an hour per address, not once a request."""
    now = time.monotonic()
    if len(_refused) > 1000:
        _refused.clear()
    if now - _refused.get(address, -3600.0) >= 3600:
        _refused[address] = now
        print(f"{address} isn't on ADLEROS_NETWORKS: no answer", file=sys.stderr, flush=True)
        # Your proxy says a private address visited: most likely its Docker
        # network's gateway, which is what Tailscale makes every visitor look
        # like when its firewall rules come before Docker's (after a reboot).
        try:
            private = ipaddress.ip_address(address).is_private
        except ValueError:
            private = False
        if via_proxy and private:
            print("  (through your reverse proxy: if that's its Docker network's gateway, Tailscale is"
                  " hiding visitors' addresses; sudo tailscale set --snat-subnet-routes=false stops it)",
                  file=sys.stderr, flush=True)


# ------------------------------------------------------------- live tv

# Live TV: channels from your M3U playlists (an address, or a .m3u file in
# your storage), played in adlerOS. A channel's stream and its logo come
# through here (IPTV streams are rarely HTTPS and never allow another
# page): a playlist's addresses are rewritten to /api/iptv/via, each signed,
# so this relays only what your playlists name, never an address of the
# page's choosing.
IPTV_FILE = DATA / "iptv.json"
IPTV_CACHE_SECONDS = 600
_iptv = {"at": 0.0, "key": None, "channels": [], "errors": [], "lock": threading.Lock()}
IPTV_UA = "Mozilla/5.0 (adlerOS Live TV)"


def iptv_settings():
    try:
        got = json.loads(IPTV_FILE.read_text())
    except (OSError, ValueError):
        got = {}
    lists = [x for x in got.get("playlists") or [] if isinstance(x, dict) and isinstance(x.get("url"), str)]
    favs = [x for x in got.get("favorites") or [] if isinstance(x, str)]
    return {"playlists": lists, "favorites": favs}


def iptv_save(settings):
    write_private(IPTV_FILE, json.dumps(settings))
    _iptv["at"] = 0.0


def iptv_sign(url):
    return hmac.new(SESSION_SECRET, b"iptv:" + url.encode(), hashlib.sha256).hexdigest()[:32]


def iptv_via(url, kind="s"):
    return f"/api/iptv/via?k={kind}&u={urllib.parse.quote(url, safe='')}&s={iptv_sign(url)}"


def iptv_fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": IPTV_UA, "Accept": "*/*"})
    return urllib.request.urlopen(req, timeout=timeout)


def iptv_read_list(source):
    """A playlist's text: from the internet, or a .m3u in your storage."""
    if source.startswith("/user/"):
        _, real = locate(source)
        if not real or not real.is_file():
            raise OSError(f"{source}: no such file")
        return real.read_text(errors="replace")[:20_000_000]
    with iptv_fetch(source, timeout=30) as r:
        return r.read(20_000_000).decode("utf-8", "replace")


def iptv_parse(text, list_name):
    """[{id, name, logo, group, url}] from an M3U's #EXTINF lines."""
    out, meta = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', line))
            name = line.rsplit(",", 1)[-1].strip() if "," in line else attrs.get("tvg-name", "")
            meta = {"name": name or attrs.get("tvg-name") or "Channel", "logo": attrs.get("tvg-logo", ""),
                    "group": (attrs.get("group-title") or "").split(";")[0].strip() or list_name}
        elif line and not line.startswith("#") and meta is not None:
            if re.match(r"https?://", line):
                cid = hashlib.sha1(line.encode()).hexdigest()[:16]
                out.append({"id": cid, **meta, "url": line})
            meta = None
    return out


def iptv_channels(again=False):
    settings = iptv_settings()
    key = json.dumps(settings["playlists"])
    with _iptv["lock"]:
        if not again and _iptv["key"] == key and time.monotonic() - _iptv["at"] < IPTV_CACHE_SECONDS:
            return _iptv["channels"], _iptv["errors"]
        channels, errors, seen = [], [], set()
        for pl in settings["playlists"]:
            try:
                for c in iptv_parse(iptv_read_list(pl["url"]), pl.get("name") or "Channels"):
                    if c["id"] not in seen:
                        seen.add(c["id"])
                        channels.append(c)
            except (OSError, ValueError) as e:
                errors.append(f"{pl.get('name') or pl['url']}: {str(e)[:120]}")
        _iptv.update(at=time.monotonic(), key=key, channels=channels, errors=errors)
        return channels, errors


def iptv_rewrite(text, base):
    """An HLS playlist with every address in it through /api/iptv/via."""
    def via(uri):
        return iptv_via(urllib.parse.urljoin(base, uri.strip()))
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            out.append(via(s))
        elif s.startswith("#") and 'URI="' in s:
            out.append(re.sub(r'URI="([^"]+)"', lambda m: f'URI="{via(m[1])}"', line))
        else:
            out.append(line)
    return "\n".join(out) + "\n"


# ------------------------------------------------------------- contacts

# Contacts: the people in Monica (a personal CRM), read and written through
# its API with a token made in Monica (Settings, API) and pasted once in
# Contacts; it stays here, the page never sees it. Monica is at MONICA_URL,
# else this machine's address and its port.
CONTACTS_KEY_FILE = DATA / "contacts-monica.json"
CONTACT_ID = re.compile(r"[0-9]{1,12}")


def monica_conn():
    """(url or None, token or None)."""
    try:
        saved = json.loads(CONTACTS_KEY_FILE.read_text())
    except (OSError, ValueError):
        saved = None
    url = install_setting("MONICA_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "monica" or a.get("known") == "monica"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    token = saved.get("token") if isinstance(saved, dict) else None
    return url, token if isinstance(token, str) and token else None


def monica_json(path, query=None, body=None, method="GET", token=None, timeout=20):
    url, saved = monica_conn()
    token = token or saved
    if not url or not token:
        raise LookupError("Monica isn't connected")
    full = f"{url}/api/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    req = urllib.request.Request(full, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/json",
                                          **({"Content-Type": "application/json"} if body is not None else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def monica_error(e):
    if isinstance(e, LookupError):
        return "Monica isn't connected"
    if isinstance(e, urllib.error.HTTPError):
        if e.code in (401, 403):
            return "Monica refused the token (made again, or deleted?)"
        try:
            said = json.loads(e.read() or b"{}")
            msg = said.get("error", {}).get("message") if isinstance(said.get("error"), dict) else said.get("message")
            if isinstance(msg, list):
                msg = " ".join(map(str, msg))
            if msg:
                return f"Monica: {msg}"
        except (OSError, ValueError, AttributeError):
            pass
        return f"Monica said {e.code}"
    return "Monica didn't answer. Is it running?"


def contacts_status():
    url, token = monica_conn()
    out = {"configured": bool(url and token), "url": url}
    if not url:
        return {**out, "error": "nomonica"}
    if not token:
        return {**out, "error": "nokey"}
    try:
        me = monica_json("me", timeout=8).get("data") or {}
        out.update(ok=True, user=" ".join(x for x in (me.get("first_name"), me.get("last_name")) if x))
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"monica {e.code}"
    except (OSError, ValueError) as e:
        out.update(error="unreachable", why=str(e)[:160])
    return out


def contacts_connect(token):
    """Tries the token; kept if Monica takes it. An empty one: forget it."""
    if not token:
        try:
            CONTACTS_KEY_FILE.unlink()
        except FileNotFoundError:
            pass
        return {"ok": True, "forgot": True}
    url, _ = monica_conn()
    if not url:
        return {"ok": False, "error": "Monica isn't among your apps here: install it from the App Store, or set MONICA_URL in the settings file."}
    try:
        me = monica_json("me", token=token, timeout=10).get("data") or {}
    except (urllib.error.HTTPError, OSError, ValueError) as e:
        return {"ok": False, "error": monica_error(e)}
    write_private(CONTACTS_KEY_FILE, json.dumps({"token": token}))
    return {"ok": True, "user": " ".join(x for x in (me.get("first_name"), me.get("last_name")) if x)}


def contact_card(c):
    """What the list needs of a contact."""
    info = c.get("information") or {}
    avatar = info.get("avatar") or {}
    return {"id": c.get("id"), "name": c.get("complete_name") or " ".join(x for x in (c.get("first_name"), c.get("last_name")) if x) or "?",
            "first": c.get("first_name") or "", "last": c.get("last_name") or "", "nickname": c.get("nickname") or "",
            "initials": c.get("initials") or "", "color": avatar.get("default_avatar_color") or "",
            "starred": bool(c.get("is_starred")), "partial": bool(c.get("is_partial")),
            "job": (info.get("career") or {}).get("job") or "", "company": (info.get("career") or {}).get("company") or ""}


def contacts_list(query="", page=1):
    q = {"limit": 100, "page": page}  # Monica sorts only by date: by name below
    if query:
        q["query"] = query[:100]
    got = monica_json("contacts", q)
    meta = got.get("meta") or {}
    people = sorted((contact_card(c) for c in got.get("data") or [] if not c.get("is_partial")), key=lambda c: c["name"].casefold())
    return {"contacts": people,
            "page": meta.get("current_page", page), "pages": meta.get("last_page", 1), "total": meta.get("total")}


def contact_detail(cid):
    c = monica_json(f"contacts/{cid}", {"with": "contactfields"}).get("data") or {}
    info = c.get("information") or {}
    birth = ((info.get("dates") or {}).get("birthdate") or {})
    notes = monica_json(f"contacts/{cid}/notes", {"limit": 100}).get("data") or []
    return {**contact_card(c), "description": c.get("description") or "",
            "birthday": {"date": (birth.get("date") or "")[:10], "yearUnknown": bool(birth.get("is_year_unknown")),
                         "ageBased": bool(birth.get("is_age_based"))} if birth.get("date") else None,
            "fields": [{"id": f.get("id"), "value": f.get("content") or f.get("data") or "",
                        "type": (f.get("contact_field_type") or {}).get("name") or "",
                        "kind": (f.get("contact_field_type") or {}).get("type") or ""} for f in c.get("contactFields") or c.get("contact_fields") or []],
            "addresses": [", ".join(x for x in (a.get("street"), a.get("city"), a.get("province"), a.get("postal_code"),
                                                (a.get("country") or {}).get("name") if isinstance(a.get("country"), dict) else a.get("country")) if x)
                          for a in c.get("addresses") or []],
            "tags": [t.get("name") for t in c.get("tags") or [] if t.get("name")],
            "notes": [{"id": n.get("id"), "body": n.get("body") or "", "at": (n.get("created_at") or "")[:10]} for n in notes],
            "url": monica_conn()[0] and f"{monica_conn()[0]}/people/{c.get('hash_id') or cid}"}


def contact_fields_body(body):
    """Monica's contact fields from the page's: names, nickname, description, birthday."""
    first = str(body.get("first") or "").strip()[:50]
    if not first:
        raise ValueError("A first name, at least.")
    out = {"first_name": first, "last_name": str(body.get("last") or "").strip()[:100] or None,
           "nickname": str(body.get("nickname") or "").strip()[:100] or None,
           "description": str(body.get("description") or "").strip()[:2000] or None,
           "is_birthdate_known": False, "is_deceased": False, "is_deceased_date_known": False}
    bday = str(body.get("birthday") or "").strip()
    if bday:
        m = re.fullmatch(r"(?:(\d{4})-)?(\d{2})-(\d{2})", bday)
        if not m:
            raise ValueError("A birthday as YYYY-MM-DD (or MM-DD).")
        out.update(is_birthdate_known=True, birthdate_day=int(m[3]), birthdate_month=int(m[2]),
                   birthdate_year=int(m[1]) if m[1] else None, birthdate_is_age_based=False)
    return out


def contacts_write(what, body):
    cid = str(body.get("id") or "")
    if what in ("update", "delete", "field-add", "note-add") and not CONTACT_ID.fullmatch(cid):
        raise ValueError("no such contact")
    if what == "create":
        made = monica_json("contacts", body=contact_fields_body(body), method="POST").get("data") or {}
        return {"ok": True, "id": made.get("id")}
    if what == "update":
        monica_json(f"contacts/{cid}", body=contact_fields_body(body), method="PUT")
        return {"ok": True, "id": int(cid)}
    if what == "delete":
        monica_json(f"contacts/{cid}", method="DELETE")
        return {"ok": True}
    if what == "field-add":
        kind = str(body.get("kind") or "")
        value = str(body.get("value") or "").strip()[:255]
        if not value:
            raise ValueError("Nothing to add.")
        types = monica_json("contactfieldtypes", {"limit": 100}).get("data") or []
        t = next((t for t in types if (t.get("type") or "").lower() == kind or (t.get("name") or "").lower() == kind), None)
        if not t:
            raise ValueError(f"Monica has no field for {kind}.")
        monica_json("contactfields", body={"contact_field_type_id": t["id"], "contact_id": int(cid), "data": value}, method="POST")
        return {"ok": True}
    if what in ("field-delete", "note-delete"):
        fid = str(body.get("fieldId") or body.get("noteId") or "")
        if not CONTACT_ID.fullmatch(fid):
            raise ValueError("no such field")
        monica_json(f"{'contactfields' if what == 'field-delete' else 'notes'}/{fid}", method="DELETE")
        return {"ok": True}
    if what == "note-add":
        text = str(body.get("body") or "").strip()[:20000]
        if not text:
            raise ValueError("An empty note.")
        monica_json("notes", body={"body": text, "contact_id": int(cid), "is_favorited": False}, method="POST")
        return {"ok": True}
    raise ValueError("unknown")


# Contacts on CardDAV: the address book your phone keeps (Radicale's, at
# CalDAV's address and with its login unless CARDDAV_URL / CARDDAV_USER /
# CARDDAV_PASSWORD say otherwise). Names, numbers, emails, birthday, company
# and a note are read from and written to each vCard; everything else in it
# (its photo, addresses, your phone's own labels and fields) is kept as it
# is. Monica, when it's connected, is the extras: a person found there by
# name is linked (data/contacts-links.json) and its notes shown; a note for
# someone Monica hasn't met makes them there first; a new name or birthday
# goes to Monica too.
CARD_NS = "urn:ietf:params:xml:ns:carddav"
DAV["card"] = CARD_NS
CARDDAV_FRESH = 20
CONTACTS_LINKS = DATA / "contacts-links.json"
CARD_ID = re.compile(r"[0-9a-f]{16}")
_carddav = {"key": None, "book": None, "books": None, "tag": None, "cards": [], "at": 0}
_carddav_lock = threading.Lock()
CARD_FIELDS = ("FN", "N", "NICKNAME", "ORG", "TITLE", "TEL", "EMAIL", "BDAY", "NOTE", "REV", "PRODID")
PHONE_TYPES = {"mobile": "CELL", "iphone": "IPHONE,CELL", "home": "HOME", "work": "WORK", "main": "MAIN", "other": "OTHER"}
EMAIL_TYPES = {"home": "INTERNET,HOME", "work": "INTERNET,WORK", "other": "INTERNET"}


def carddav():
    """(url, (user, password)): the address book's server and login."""
    url = install_setting("CARDDAV_URL").rstrip("/") or caldav()[0]
    user, password = install_setting("CARDDAV_USER"), install_setting("CARDDAV_PASSWORD")
    login = (user, password) if user and password else caldav()[1]
    return url, login


def carddav_books(url, login):
    """The address books: [{href, name, tag}], from the principal's home."""
    ask = (f'<d:propfind xmlns:d="DAV:" xmlns:card="{CARD_NS}"><d:prop><d:current-user-principal/>'
           '<card:addressbook-home-set/></d:prop></d:propfind>')
    homes = []
    for start in (url + "/", urllib.parse.urljoin(url + "/", "/.well-known/carddav")):
        try:
            at, data = dav("PROPFIND", start, login, ask, "0")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise
            continue
        found = (dav_responses(data) or [("", {})])[0][1]
        home = dav_href(found.get(f"{{{CARD_NS}}}addressbook-home-set"))
        principal = dav_href(found.get(f"{{{DAV['d']}}}current-user-principal"))
        if not home and principal:
            at, data = dav("PROPFIND", urllib.parse.urljoin(at, principal), login, ask, "0")
            home = dav_href((dav_responses(data) or [("", {})])[0][1].get(f"{{{CARD_NS}}}addressbook-home-set")) or principal
        if home:
            homes.append(urllib.parse.urljoin(at, home))
            break
    books = []
    for home in homes:
        at, data = dav("PROPFIND", home, login, f'<d:propfind xmlns:d="DAV:" xmlns:cs="http://calendarserver.org/ns/"><d:prop><d:resourcetype/>'
                       '<d:displayname/><cs:getctag/><d:sync-token/></d:prop></d:propfind>', "1")
        for href, found in dav_responses(data):
            kind = found.get(f"{{{DAV['d']}}}resourcetype")
            if kind is None or kind.find("card:addressbook", DAV) is None:
                continue
            name = (found[f"{{{DAV['d']}}}displayname"].text or "").strip() if f"{{{DAV['d']}}}displayname" in found else ""
            tag = "".join((found[k].text or "") for k in (f"{{{DAV['cs']}}}getctag", f"{{{DAV['d']}}}sync-token") if k in found)
            full = urllib.parse.urljoin(at, href)
            books.append({"href": full, "name": name or urllib.parse.unquote(href.rstrip("/").rsplit("/", 1)[-1]), "tag": tag})
    if not books:
        raise LookupError("no address book there")
    return books


# vCards: lines unfolded, each split into its group, name, parameters and
# value; written back folded, the lines we didn't change exactly as they came.
def vcard_lines(text):
    out = []
    for line in re.split(r"\r\n|\n|\r", text):
        if line[:1] in (" ", "\t") and out:
            out[-1] += line[1:]
        elif line.strip():
            out.append(line)
    return out


def vcard_prop(line):
    quoted, cut = False, len(line)
    for i, ch in enumerate(line):
        if ch == '"':
            quoted = not quoted
        elif ch == ":" and not quoted:
            cut = i
            break
    head, value = line[:cut], line[cut + 1:]
    parts = re.split(r';(?=(?:[^"]*"[^"]*")*[^"]*$)', head)
    name, group = parts[0], None
    if "." in name:
        group, name = name.split(".", 1)
    params = {}
    for part in parts[1:]:
        key, eq, val = part.partition("=")
        if not eq:
            key, val = "TYPE", key  # vCard 2.1's bare types
        params.setdefault(key.upper(), []).extend(v.strip('"') for v in val.split(",") if v)
    return {"group": group, "name": name.upper(), "params": params, "value": value, "raw": line}


def vtext(v):
    return re.sub(r"\\([\\,;nN:])", lambda m: "\n" if m[1] in "nN" else m[1], v or "")


def vesc(s):
    return str(s).replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")


def vfold(line):
    """Lines of at most 75 octets, continued with a space."""
    out, cur = [], b""
    for ch in line:
        b = ch.encode()
        if len(cur) + len(b) > (75 if not out else 74):
            out.append(cur.decode())
            cur = b""
        cur += b
    out.append(cur.decode())
    return "\r\n ".join(out)


def vcard_props(text):
    lines = vcard_lines(text)
    inside = [vcard_prop(l) for l in lines]
    return [p for p in inside if p["name"] not in ("BEGIN", "END")]


def vcard_label(p, props):
    """A number's or email's label: your phone's own (X-ABLabel), else its type."""
    if p["group"]:
        own = next((q for q in props if q["group"] == p["group"] and q["name"] == "X-ABLABEL"), None)
        v = vtext(own["value"]).strip() if own else ""
        if v:  # an empty one (as phones write it) says nothing: its type does
            m = re.fullmatch(r"_\$!<(.+)>!\$_", v)
            return (m[1] if m else v).lower()
    types = [t.lower() for t in p["params"].get("TYPE", [])]
    for t, label in (("iphone", "iphone"), ("cell", "mobile"), ("main", "main"), ("work", "work"), ("home", "home")):
        if t in types:
            return label
    return "other"


def vcard_bday(v):
    v = (v or "").strip()
    m = re.fullmatch(r"(\d{4})-?(\d{2})-?(\d{2})(?:T.*)?", v)
    if m:
        return f"{m[2]}-{m[3]}" if m[1] in ("1604", "0000") else f"{m[1]}-{m[2]}-{m[3]}"
    m = re.fullmatch(r"--(\d{2})-?(\d{2})", v)
    return f"{m[1]}-{m[2]}" if m else ""


def card_id(path):
    return hashlib.sha1(path.encode()).hexdigest()[:16]


def card_info(path, etag, text):
    props = vcard_props(text)
    get = lambda n: next((p for p in props if p["name"] == n), None)
    n = get("N")
    parts = [vtext(x) for x in re.split(r"(?<!\\);", n["value"])] if n else []
    last, first = (parts + ["", ""])[0], (parts + ["", ""])[1]
    org = vtext(re.split(r"(?<!\\);", get("ORG")["value"])[0]) if get("ORG") else ""
    fn = vtext(get("FN")["value"]).strip() if get("FN") else ""
    name = fn or " ".join(x for x in (first, last) if x) or org or "?"
    words = [w for w in re.split(r"\s+", name) if w]
    return {"id": card_id(path), "path": path, "etag": etag, "uid": vtext(get("UID")["value"]) if get("UID") else "",
            "name": name, "first": first, "last": last, "nickname": vtext(get("NICKNAME")["value"]) if get("NICKNAME") else "",
            "company": org, "job": vtext(get("TITLE")["value"]) if get("TITLE") else "",
            "initials": "".join(w[0] for w in words[:2]).upper(),
            "phones": [{"type": vcard_label(p, props), "value": vtext(p["value"]).replace("tel:", "")} for p in props if p["name"] == "TEL"],
            "emails": [{"type": vcard_label(p, props), "value": vtext(p["value"])} for p in props if p["name"] == "EMAIL"],
            "birthday": vcard_bday(get("BDAY")["value"]) if get("BDAY") else "",
            "addresses": [", ".join(x for x in (vtext(y).replace("\n", ", ") for y in re.split(r"(?<!\\);", p["value"])) if x.strip())
                          for p in props if p["name"] == "ADR"],
            "note": vtext(get("NOTE")["value"]) if get("NOTE") else "",
            "photo": bool(get("PHOTO"))}


def card_text(old_text, f, uid=None):
    """The vCard with these fields as given, the rest of it as it was."""
    props = vcard_props(old_text) if old_text else [vcard_prop("VERSION:3.0")]
    version = next((p["value"] for p in props if p["name"] == "VERSION"), "3.0")
    gone = {p["group"] for p in props if p["name"] in ("TEL", "EMAIL") and p["group"]}
    keep = [p["raw"] for p in props if p["name"] not in CARD_FIELDS and not (p["group"] and p["group"] in gone)]
    if uid and not any(p["name"] == "UID" for p in props):
        keep.append(f"UID:{vesc(uid)}")
    first, last = f.get("first", "").strip(), f.get("last", "").strip()
    # The name's other parts (a middle name, a prefix like "Uncle", a suffix)
    # as they were, and its full form too unless first or last changed.
    old_n = next((p for p in props if p["name"] == "N"), None)
    parts = ([vtext(x) for x in re.split(r"(?<!\\);", old_n["value"])] if old_n else []) + ["", "", "", "", ""]
    middle, prefix, suffix = parts[2], parts[3], parts[4]
    old_fn = next((vtext(p["value"]).strip() for p in props if p["name"] == "FN"), "")
    if old_fn and (parts[1].strip(), parts[0].strip()) == (first, last):
        name = old_fn
    else:
        name = " ".join(x for x in (prefix, first, middle, last, suffix) if x) or f.get("company", "").strip() or "?"
    lines = [f"FN:{vesc(name)}", f"N:{vesc(last)};{vesc(first)};{vesc(middle)};{vesc(prefix)};{vesc(suffix)}"]
    if f.get("nickname", "").strip():
        lines.append(f"NICKNAME:{vesc(f['nickname'].strip())}")
    if f.get("company", "").strip():
        # Its department (ORG's later parts), as it was.
        old_org = next((p["value"] for p in props if p["name"] == "ORG"), "")
        rest = re.split(r"(?<!\\);", old_org)[1:] if old_org else []
        lines.append("ORG:" + ";".join([vesc(f["company"].strip()), *rest]))
    if f.get("job", "").strip():
        lines.append(f"TITLE:{vesc(f['job'].strip())}")
    n = 0
    for kind, items, types in (("TEL", f.get("phones", []), PHONE_TYPES), ("EMAIL", f.get("emails", []), EMAIL_TYPES)):
        for item in items:
            value, label = item["value"].strip(), item["type"].strip().lower()
            if not value:
                continue
            if label == "other":  # no type, as the phone had it
                lines.append(f"{kind}:{vesc(value) if kind == 'EMAIL' else value}")
            elif label in types:
                lines.append(f"{kind};TYPE={types[label]}:{vesc(value) if kind == 'EMAIL' else value}")
            else:  # your own label, the way phones write one
                n += 1
                lines += [f"adler{n}.{kind}:{vesc(value) if kind == 'EMAIL' else value}", f"adler{n}.X-ABLabel:{vesc(label)}"]
    bday = f.get("birthday", "").strip()
    if bday:
        lines.append(f"BDAY:{bday}" if len(bday) == 10 else (f"BDAY:--{bday.replace('-', '')}" if version.startswith("4") else f"BDAY;X-APPLE-OMIT-YEAR=1604:1604-{bday}"))
    if f.get("note", "").strip():
        lines.append(f"NOTE:{vesc(f['note'].strip())}")
    lines += ["PRODID:-//adlerOS//Contacts//EN", "REV:" + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())]
    version_line = [f"VERSION:{version}"]
    rest = [l for l in keep if not l.upper().startswith("VERSION:")]
    return "\r\n".join(["BEGIN:VCARD", *version_line, *(vfold(l) for l in rest + lines), "END:VCARD"]) + "\r\n"


def carddav_state(force=False):
    """The address book's cards (asked again after CARDDAV_FRESH seconds, read
    again only when its tag moved)."""
    url, login = carddav()
    if not url or not login:
        raise LookupError("not set up")
    with _carddav_lock:
        key = (url, login, install_setting("CARDDAV_BOOK"))
        if _carddav["key"] != key:
            _carddav.update(key=key, book=None, books=None, tag=None, cards=[], at=0)
        if force or not _carddav["book"] or time.time() - _carddav["at"] > CARDDAV_FRESH:
            books = carddav_books(url, login)
            want = install_setting("CARDDAV_BOOK")
            book = next((b for b in books if want and want in (b["name"], b["href"].rstrip("/").rsplit("/", 1)[-1])), books[0])
            if force or book["href"] != (_carddav["book"] or {}).get("href") or not book["tag"] or book["tag"] != _carddav["tag"]:
                ask = (f'<card:addressbook-query xmlns:d="DAV:" xmlns:card="{CARD_NS}"><d:prop><d:getetag/>'
                       '<card:address-data/></d:prop></card:addressbook-query>')
                at, data = dav("REPORT", book["href"], login, ask, "1", timeout=60)
                cards = []
                for href, found in dav_responses(data):
                    item = found.get(f"{{{CARD_NS}}}address-data")
                    if item is None or not item.text:
                        continue
                    etag = (found[f"{{{DAV['d']}}}getetag"].text or "").strip() if f"{{{DAV['d']}}}getetag" in found else ""
                    path = urllib.parse.urlsplit(urllib.parse.urljoin(at, href)).path
                    try:
                        cards.append({**card_info(path, etag, item.text), "text": item.text})
                    except (ValueError, IndexError, KeyError):
                        continue
                _carddav.update(cards=cards, tag=book["tag"])
            _carddav.update(book=book, books=books, at=time.time())
        return _carddav["book"], _carddav["cards"]


def carddav_status():
    url, login = carddav()
    if not url:
        return {"ok": False, "error": "noserver"}
    if not login:
        return {"ok": False, "error": "nologin"}
    try:
        book, cards = carddav_state()
        return {"ok": True, "book": book["name"], "count": len(cards), "books": [b["name"] for b in _carddav["books"] or []]}
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "refused" if e.code in (401, 403) else f"carddav {e.code}"}
    except LookupError:
        return {"ok": False, "error": "nobook"}
    except (OSError, ValueError, ElementTree.ParseError) as e:
        return {"ok": False, "error": "unreachable", "why": str(e)[:160]}


def card_by_id(cid):
    _, cards = carddav_state()
    return next((c for c in cards if c["id"] == cid), None)


def card_public(c):
    return {k: v for k, v in c.items() if k not in ("text", "path", "etag")}


# Monica's side of a person: linked by uid once found (or made).
def contacts_links():
    try:
        got = json.loads(CONTACTS_LINKS.read_text())
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def contacts_link(uid, mid):
    links = contacts_links()
    if mid is None:
        links.pop(uid, None)
    else:
        links[uid] = mid
    write_private(CONTACTS_LINKS, json.dumps(links))


def monica_for(card, make=False):
    """The Monica id for a card: linked, else found by name (and linked), else
    made, if `make`; None without Monica."""
    url, token = monica_conn()
    if not url or not token:
        return None
    key = card["uid"] or card["id"]
    mid = contacts_links().get(key)
    if mid:
        return mid
    want = card["name"].casefold()
    for c in monica_json("contacts", {"query": card["name"][:100], "limit": 20}).get("data") or []:
        full = (c.get("complete_name") or " ".join(x for x in (c.get("first_name"), c.get("last_name")) if x)).casefold()
        if full == want and not c.get("is_partial"):
            contacts_link(key, c["id"])
            return c["id"]
    if not make:
        return None
    body = contact_fields_body({"first": card["first"] or card["name"], "last": card["last"], "nickname": card["nickname"],
                                "birthday": card["birthday"]})
    made = monica_json("contacts", body=body, method="POST").get("data") or {}
    if made.get("id"):
        contacts_link(key, made["id"])
    return made.get("id")


def card_detail(cid):
    c = card_by_id(cid)
    if not c:
        raise KeyError("no such contact")
    out = {**card_public(c), "monica": None, "monicaOn": all(monica_conn())}
    try:
        mid = monica_for(c)
        if mid:
            m = monica_json(f"contacts/{mid}").get("data") or {}
            notes = monica_json(f"contacts/{mid}/notes", {"limit": 100}).get("data") or []
            out["monica"] = {"id": mid, "description": m.get("description") or "",
                             "notes": [{"id": n.get("id"), "body": n.get("body") or "", "at": (n.get("created_at") or "")[:10]} for n in notes],
                             "url": f"{monica_conn()[0]}/people/{m.get('hash_id') or mid}"}
    except urllib.error.HTTPError as e:
        if e.code == 404:  # gone from Monica: the link goes too
            contacts_link(c["uid"] or c["id"], None)
        out["monicaError"] = monica_error(e)
    except (LookupError, OSError, ValueError) as e:
        out["monicaError"] = monica_error(e)
    return out


def card_fields(body):
    """What the page sent for a card, checked."""
    f = {}
    for key, limit in (("first", 100), ("last", 100), ("nickname", 100), ("company", 200), ("job", 200), ("note", 5000)):
        v = body.get(key, "")
        if not isinstance(v, str) or len(v) > limit:
            raise ValueError(f"{key}: text, up to {limit}")
        f[key] = v
    if not (f["first"].strip() or f["last"].strip() or f["company"].strip()):
        raise ValueError("A name (or a company), at least.")
    for key in ("phones", "emails"):
        items = body.get(key, [])
        if not isinstance(items, list) or len(items) > 30 or not all(isinstance(i, dict) and isinstance(i.get("value"), str) and isinstance(i.get("type"), str)
                                                                    and len(i["value"]) <= 200 and len(i["type"]) <= 40 for i in items):
            raise ValueError(f"{key}: up to 30, each a type and a value")
        if any(re.search(r"[\r\n]", i["value"] + i["type"]) for i in items):
            raise ValueError(f"{key}: one line each")
        f[key] = [{"type": i["type"], "value": i["value"]} for i in items]
    bday = str(body.get("birthday") or "").strip()
    if bday and not re.fullmatch(r"(\d{4}-)?\d{2}-\d{2}", bday):
        raise ValueError("A birthday as YYYY-MM-DD (or MM-DD).")
    f["birthday"] = bday
    return f


def card_write(what, body):
    url, login = carddav()
    if not url or not login:
        raise LookupError("not set up")
    if what == "card-save":
        f = card_fields(body)
        cid = str(body.get("id") or "")
        if cid:
            c = card_by_id(cid) if CARD_ID.fullmatch(cid) else None
            if not c:
                raise KeyError("no such contact")
            target = urllib.parse.urljoin(url + "/", c["path"])
            status, headers, raw = dav_raw("GET", target, login)
            text = card_text(raw.decode("utf-8", "replace"), f)
            dav_raw("PUT", target, login, text.encode(), {"Content-Type": "text/vcard; charset=utf-8", "If-Match": headers.get("ETag") or c["etag"]})
            # Monica's copy of the name and birthday, when they're linked.
            try:
                mid = contacts_links().get(c["uid"] or c["id"])
                if mid and all(monica_conn()):
                    m = monica_json(f"contacts/{mid}").get("data") or {}
                    monica_json(f"contacts/{mid}", body=contact_fields_body({"first": f["first"] or f["company"], "last": f["last"], "nickname": f["nickname"],
                                "birthday": f["birthday"], "description": m.get("description") or ""}), method="PUT")
            except (urllib.error.HTTPError, OSError, ValueError, LookupError):
                pass
            carddav_state(force=True)
            return {"ok": True, "id": cid}
        book, _ = carddav_state()
        uid = str(uuid.uuid4()).upper()
        target = book["href"].rstrip("/") + f"/{uid}.vcf"
        dav_raw("PUT", target, login, card_text("", f, uid=uid).encode(), {"Content-Type": "text/vcard; charset=utf-8", "If-None-Match": "*"})
        carddav_state(force=True)
        return {"ok": True, "id": card_id(urllib.parse.urlsplit(target).path)}
    if what == "card-delete":
        c = card_by_id(str(body.get("id") or ""))
        if not c:
            raise KeyError("no such contact")
        dav_raw("DELETE", urllib.parse.urljoin(url + "/", c["path"]), login, None, {"If-Match": c["etag"]} if c["etag"] else {})
        carddav_state(force=True)
        return {"ok": True}
    if what == "card-note-add":
        c = card_by_id(str(body.get("id") or ""))
        if not c:
            raise KeyError("no such contact")
        text = str(body.get("body") or "").strip()[:20000]
        if not text:
            raise ValueError("An empty note.")
        mid = monica_for(c, make=True)
        if not mid:
            raise LookupError("Monica isn't connected")
        monica_json("notes", body={"body": text, "contact_id": int(mid), "is_favorited": False}, method="POST")
        return {"ok": True}
    raise ValueError("unknown")


# ------------------------------------------------------------- videos
#
# Videos: Jellyfin's films, shows and documentaries (online: a key pasted
# once, like Audiobookshelf's), or, without it, the video files in your
# Media folders (offline). The key stays here: pictures and streams come
# through adlerOS, and your place goes back to Jellyfin as you watch.

VIDEOS_KEY_FILE = DATA / "videos-jellyfin.json"
VIDEOS_PROGRESS = DATA / "videos-progress.json"
VIDEOS_CACHE = DATA / "videos-cache"
VIDEO_SUFFIXES = {".mp4", ".m4v", ".webm", ".mov", ".mkv", ".ogv"}
JF_ID_RE = re.compile(r"^[0-9a-f]{32}$")
JF_TYPES = {"Movie": "movie", "Series": "series", "Episode": "episode", "Season": "season", "Video": "video",
            "MusicVideo": "video", "BoxSet": "folder", "Folder": "folder", "CollectionFolder": "folder"}
_videos_progress_lock = threading.Lock()


def jf_conn():
    """(url, {token, user, name}) or (url or None, None)."""
    try:
        saved = json.loads(VIDEOS_KEY_FILE.read_text())
    except (OSError, ValueError):
        saved = None
    url = install_setting("JELLYFIN_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "jellyfin" or a.get("known") == "jellyfin"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    return url, saved if isinstance(saved, dict) and saved.get("token") else None


def jf_open(path, query=None, body=None, method="GET", headers=None, timeout=20, token=None):
    url, saved = jf_conn()
    key = token or (saved or {}).get("token")
    if not url or not key:
        raise LookupError("not set up")
    full = f"{url}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(full, data=data, method=method, headers={
        "Authorization": f'MediaBrowser Client="adlerOS", Device="adlerOS", DeviceId="adleros", Version="1", Token="{key}"',
        "Accept": "application/json", **({"Content-Type": "application/json"} if data else {}), **(headers or {})})
    return urllib.request.urlopen(request, timeout=timeout)


def jf_json(path, query=None, body=None, method="GET", timeout=20, token=None):
    with jf_open(path, query, body, method, timeout=timeout, token=token) as r:
        raw = r.read()
    try:
        return json.loads(raw) if raw else {}
    except ValueError:
        return {}


def jf_error(e):
    if isinstance(e, urllib.error.HTTPError):
        return "Jellyfin refused: the key can't do that" if e.code in (401, 403) else f"Jellyfin said {e.code}"
    if isinstance(e, LookupError):
        return "Jellyfin isn't connected"
    return "Jellyfin didn't answer"


def jf_user():
    _, saved = jf_conn()
    if not saved or not saved.get("user"):
        raise LookupError("not set up")
    return saved["user"]


def jf_item(i):
    """One of Jellyfin's items, as Videos shows it."""
    t = i.get("Type")
    ud = i.get("UserData") or {}
    out = {"id": i.get("Id"), "name": i.get("Name") or "", "type": JF_TYPES.get(t, "video"), "year": i.get("ProductionYear"),
           "overview": (i.get("Overview") or "")[:3000], "runtime": round(i["RunTimeTicks"] / 1e7) if i.get("RunTimeTicks") else None,
           "pos": round((ud.get("PlaybackPositionTicks") or 0) / 1e7), "played": bool(ud.get("Played")),
           "image": bool((i.get("ImageTags") or {}).get("Primary")), "unplayed": ud.get("UnplayedItemCount")}
    if t == "Episode":
        out.update(series=i.get("SeriesName") or "", seriesId=i.get("SeriesId"), season=i.get("ParentIndexNumber"), episode=i.get("IndexNumber"))
    return out


JF_FIELDS = "Overview,ProductionYear"


def jf_home():
    uid = jf_user()
    views = jf_json("/UserViews", {"userId": uid}).get("Items") or []
    libs = [{"id": v["Id"], "name": v.get("Name") or "", "kind": v.get("CollectionType") or ""} for v in views
            if (v.get("CollectionType") or "") in ("", "movies", "tvshows", "homevideos", "mixed", "boxsets", "musicvideos")]
    # All at once: on a Pi each of these takes Jellyfin a moment.
    with ThreadPoolExecutor(max_workers=6) as pool:
        resume_f = pool.submit(jf_json, "/UserItems/Resume", {"userId": uid, "Limit": 20, "Fields": JF_FIELDS, "MediaTypes": "Video"})
        next_f = pool.submit(jf_json, "/Shows/NextUp", {"userId": uid, "Limit": 20, "Fields": JF_FIELDS})
        latest_f = [(lib, pool.submit(jf_json, "/Items/Latest", {"userId": uid, "ParentId": lib["id"], "Limit": 16, "Fields": JF_FIELDS})) for lib in libs[:12]]
        resume = [jf_item(i) for i in resume_f.result().get("Items") or []]
        nxt = [jf_item(i) for i in next_f.result().get("Items") or []]
        shelves = []
        for lib, f in latest_f:
            got = f.result()
            items = [jf_item(i) for i in (got if isinstance(got, list) else [])]
            if items:
                shelves.append({"library": lib, "items": items})
    seen = {i["id"] for i in resume}
    return {"libraries": libs, "resume": resume, "next": [i for i in nxt if i["id"] not in seen], "latest": shelves}


def jf_library(lib, start, sort):
    uid = jf_user()
    order = {"name": ("SortName", "Ascending"), "added": ("DateCreated", "Descending"), "year": ("ProductionYear,SortName", "Descending")}.get(sort, ("SortName", "Ascending"))
    got = jf_json("/Items", {"userId": uid, "ParentId": lib, "Recursive": "true", "IncludeItemTypes": "Movie,Series,Video,MusicVideo,BoxSet",
                             "SortBy": order[0], "SortOrder": order[1], "StartIndex": start, "Limit": 120, "Fields": JF_FIELDS})
    return {"items": [jf_item(i) for i in got.get("Items") or []], "total": got.get("TotalRecordCount") or 0}


def jf_detail(item_id):
    uid = jf_user()
    item = jf_item(jf_json(f"/Items/{item_id}", {"userId": uid}))
    if item["type"] == "series":
        eps = jf_json(f"/Shows/{item_id}/Episodes", {"userId": uid, "Fields": JF_FIELDS}).get("Items") or []
        seasons = {}
        for e in eps:
            n = e.get("ParentIndexNumber")
            seasons.setdefault(n, {"name": e.get("SeasonName") or (f"Season {n}" if n is not None else "Episodes"), "number": n, "episodes": []})["episodes"].append(jf_item(e))
        item["seasons"] = [seasons[k] for k in sorted(seasons, key=lambda n: (n is None, n or 0))]
    elif item["type"] == "folder":
        item["items"] = jf_library(item_id, 0, "name")["items"]
    return item


def jf_search(q):
    uid = jf_user()
    got = jf_json("/Items", {"userId": uid, "searchTerm": q[:100], "Recursive": "true", "IncludeItemTypes": "Movie,Series,Episode,Video", "Limit": 60, "Fields": JF_FIELDS})
    return {"items": [jf_item(i) for i in got.get("Items") or []]}


def videos_status():
    url, saved = jf_conn()
    out = {"configured": bool(url and saved), "local": [r[1] for r in videos_roots()], "keyHere": VIDEOS_KEY_FILE.is_file()}
    if not url:
        return {**out, "source": "local", "error": "nojellyfin"}
    out["url"] = url
    if not saved:
        return {**out, "source": "local", "error": "nokey"}
    try:
        jf_json("/System/Info", timeout=8)
        out.update(ok=True, source="jellyfin", user=saved.get("name") or "")
    except urllib.error.HTTPError as e:
        out.update(source="local", error="refused" if e.code in (401, 403) else f"jellyfin {e.code}")
    except (OSError, ValueError) as e:
        out.update(source="local", error="unreachable", why=str(e)[:160])
    return out


def videos_connect(token):
    """Tries the key; kept (with whose library it reads) if Jellyfin takes it."""
    if not token:
        try:
            VIDEOS_KEY_FILE.unlink()
        except FileNotFoundError:
            pass
        return {"ok": True, "forgot": True}
    url, _ = jf_conn()
    if not url:
        return {"ok": False, "error": "Jellyfin isn't among your apps here: install it from the App Store, or set JELLYFIN_URL in the settings file."}
    try:
        users = jf_json("/Users", timeout=10, token=token)
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "Jellyfin didn't take that key." if e.code in (401, 403) else f"Jellyfin said {e.code}."}
    except (OSError, ValueError):
        return {"ok": False, "error": "Jellyfin didn't answer. Is it running?"}
    users = [u for u in users if isinstance(u, dict) and not (u.get("Policy") or {}).get("IsDisabled")] if isinstance(users, list) else []
    if not users:
        return {"ok": False, "error": "Jellyfin has no user to watch as yet: finish its setup first."}
    # An API key reads as anyone: as the first administrator (yours).
    user = next((u for u in users if (u.get("Policy") or {}).get("IsAdministrator")), users[0])
    write_private(VIDEOS_KEY_FILE, json.dumps({"token": token, "user": user["Id"], "name": user.get("Name") or ""}))
    return {"ok": True, "user": user.get("Name") or ""}


def videos_roots():
    """[(name, /user/… folder, real folder)]: the Media folders with films in them."""
    if not places_on():
        return []
    names = [n.strip() for n in install_setting("VIDEOS_DIRS", "Media/Documentaries,Media/Movies,Media/Shows,Media/Videos").split(",") if n.strip()]
    out = []
    for rel in names:
        _, real = locate(f"/user/{rel.strip('/')}")
        if real and real.is_dir():
            out.append((rel.rstrip("/").split("/")[-1], f"/user/{rel.strip('/')}", real))
    return out


def videos_progress():
    try:
        got = json.loads(VIDEOS_PROGRESS.read_text())
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def videos_local_item(virtual, real, st, prog):
    p = prog.get(virtual) or {}
    return {"id": f"l:{virtual}", "name": real.stem.replace("_", " ").replace(".", " ").strip() if real.suffix else real.name, "type": "video",
            "year": None, "overview": "", "runtime": p.get("dur"), "pos": p.get("pos") or 0, "played": bool(p.get("done")), "image": False,
            "local": virtual, "size": st.st_size, "added": st.st_mtime}


def videos_local():
    """Each Media folder's films; a folder in one (a series, say): its videos, in order."""
    prog = videos_progress()
    out = []
    for name, virtual, real in videos_roots():
        items = []
        try:
            entries = sorted(real.iterdir(), key=lambda p: pods_natural(p.name))
        except OSError:
            continue
        for child in entries[:2000]:
            if child.name.startswith("."):
                continue
            v = f"{virtual}/{child.name}"
            try:
                if child.is_file() and child.suffix.lower() in VIDEO_SUFFIXES:
                    items.append(videos_local_item(v, child, child.stat(), prog))
                elif child.is_dir():
                    eps = []
                    for f in sorted((f for f in child.rglob("*") if f.is_file() and f.suffix.lower() in VIDEO_SUFFIXES and not f.name.startswith(".")),
                                    key=lambda f: pods_natural(str(f.relative_to(child))))[:1000]:
                        eps.append(videos_local_item(f"{v}/{f.relative_to(child).as_posix()}", f, f.stat(), prog))
                    if eps:
                        items.append({"id": f"l:{v}", "name": child.name, "type": "series", "local": v, "image": False, "year": None, "overview": "",
                                      "seasons": [{"name": "Episodes", "number": None, "episodes": eps}], "unplayed": sum(1 for e in eps if not e["played"])})
            except OSError:
                continue
        out.append({"name": name, "path": virtual, "items": items})
    return out


def videos_progress_set(item_id, pos, dur, done):
    """Where you are in one: back to Jellyfin, or kept here for a file."""
    pos = max(0, int(pos or 0))
    if item_id.startswith("l:"):
        virtual = item_id[2:]
        _, real = locate(virtual)
        if not real or not real.is_file():
            return {"ok": False, "error": "no such video"}
        with _videos_progress_lock:
            prog = videos_progress()
            prog[virtual] = {"pos": 0 if done else pos, "dur": int(dur) if dur else prog.get(virtual, {}).get("dur"), "done": bool(done), "at": int(time.time())}
            if len(prog) > 5000:
                for k in sorted(prog, key=lambda k: prog[k].get("at", 0))[:len(prog) - 5000]:
                    del prog[k]
            write_private(VIDEOS_PROGRESS, json.dumps(prog))
        return {"ok": True}
    if not JF_ID_RE.match(item_id):
        return {"ok": False, "error": "not a video"}
    uid = jf_user()
    data = {"PlaybackPositionTicks": 0 if done else pos * 10_000_000, "Played": bool(done),
            "LastPlayedDate": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())}
    try:
        jf_json(f"/UserItems/{item_id}/UserData", {"userId": uid}, data, "POST")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        jf_json(f"/Users/{uid}/Items/{item_id}/UserData", None, data, "POST")  # Jellyfin before 10.9
    return {"ok": True}


# ------------------------------------------------------------- Car mode
# Navigate's places (car.js): Home, Work, the ones you named and the last
# few you went to. Kept here, so every device has the same ones.

CAR_PLACES = DATA / "car-places.json"
_car_lock = threading.Lock()


def car_text(v, limit):
    return " ".join(str(v or "").split())[:limit]


def car_places_clean(got):
    got = got if isinstance(got, dict) else {}
    named, seen = [], set()
    for p in got.get("named") or []:
        if not isinstance(p, dict):
            continue
        name, where = car_text(p.get("name"), 40), car_text(p.get("where"), 300)
        if name and where and name.lower() not in seen:
            seen.add(name.lower())
            named.append({"name": name, "where": where})
    recent = []
    for r in got.get("recent") or []:
        r = car_text(r, 300)
        if r and r not in recent:
            recent.append(r)
    return {"home": car_text(got.get("home"), 300), "work": car_text(got.get("work"), 300),
            "named": named[:20], "recent": recent[:6], "at": int(got.get("at") or 0)}


def standby_where(tz):
    """Where a time zone's city is (zone1970.tab, as tzdata has it): for
    StandBy's World clock, which marks it on the map. The browser can't be
    asked over plain HTTP, and a time zone is close enough for a map."""
    if not re.fullmatch(r"[A-Za-z_+-]+(/[A-Za-z0-9_+-]+){0,2}", tz or ""):
        return {"tz": tz, "found": False}
    try:
        for line in Path("/usr/share/zoneinfo/zone1970.tab").read_text().splitlines():
            parts = line.split("\t")
            if line.startswith("#") or len(parts) < 3 or tz not in parts[2].split(","):
                continue
            m = re.fullmatch(r"([+-])(\d{2})(\d{2})(\d{2})?([+-])(\d{3})(\d{2})(\d{2})?", parts[1])
            if not m:
                break
            lat = (int(m[2]) + int(m[3]) / 60 + int(m[4] or 0) / 3600) * (1 if m[1] == "+" else -1)
            lon = (int(m[6]) + int(m[7]) / 60 + int(m[8] or 0) / 3600) * (1 if m[5] == "+" else -1)
            return {"tz": tz, "found": True, "lat": round(lat, 2), "lon": round(lon, 2), "city": tz.split("/")[-1].replace("_", " ")}
    except OSError:
        pass
    return {"tz": tz, "found": False}


# Clock's alarms, timers, stopwatch and cities (clock.js), one copy for every
# device: each page sends what it changed and asks for others' every few
# seconds. "at" is when it last changed (the page's clock, ms); the newer wins.
CLOCK_FILE = DATA / "clock.json"
_clock_lock = threading.Lock()


# The same for Phone's favorites and recents (phone.js).
SYNCED = {"clock": CLOCK_FILE, "phone": DATA / "phone.json"}


def clock_get(file=CLOCK_FILE):
    try:
        got = json.loads(file.read_text())
        return got if isinstance(got, dict) and isinstance(got.get("data"), dict) else {"at": 0, "data": None}
    except (OSError, ValueError):
        return {"at": 0, "data": None}


def clock_set(body, file=CLOCK_FILE):
    data, at = body.get("data"), body.get("at")
    if not isinstance(data, dict) or not isinstance(at, (int, float)):
        return None
    for key in ("cities", "alarms", "recents", "timers", "favorites"):
        if key in data and not isinstance(data[key], list):
            return None
    with _clock_lock:
        now = clock_get(file)
        if at >= (now.get("at") or 0):  # an older change doesn't undo a newer one
            now = {"at": at, "data": data}
            write_private(file, json.dumps(now))
        return now


def car_places():
    try:
        return car_places_clean(json.loads(CAR_PLACES.read_text()))
    except (OSError, ValueError):
        return car_places_clean({})


def car_places_set(body):
    places = car_places_clean(body)
    places["at"] = int(time.time() * 1000)
    with _car_lock:
        write_private(CAR_PLACES, json.dumps(places))
    return places


class Handler(BaseHTTPRequestHandler):
    server_version = "homelab"
    sys_version = ""
    login_id = ""  # this request's login, once logged_in() has looked

    # Through a reverse proxy we trust, it passes the real client and scheme
    # along; anything else is talking to us directly, and its headers count
    # for nothing (they'd let anyone dodge the login lockout).
    def _from_proxy(self):
        try:
            peer = ipaddress.ip_address(self.client_address[0])
        except ValueError:
            return False
        return any(peer in network for network in TRUSTED_PROXIES)

    def client(self):
        if self._from_proxy():
            return self.headers.get("X-Real-IP", self.client_address[0])
        return self.client_address[0]

    def https(self):
        return self._from_proxy() and self.headers.get("X-Forwarded-Proto") == "https"

    def allowed(self):
        if ALLOWED_NETWORKS is None:
            return True
        try:
            who = ipaddress.ip_address(self.client())
        except ValueError:
            return False
        who = getattr(who, "ipv4_mapped", None) or who
        return any(who in network for network in ALLOWED_NETWORKS)

    # Not one of ADLEROS_NETWORKS: no answer at all, not even the lock screen.
    def parse_request(self):
        if not super().parse_request():
            return False
        if self.allowed():
            return True
        note_refused(self.client(), self._from_proxy())
        self.close_connection = True
        return False

    # SameSite cookies don't stop your other apps: every port of this machine,
    # and every name under your domain, is the same "site" to a browser. So a
    # change has to come from adlerOS's own page, which the browser vouches for.
    def cross_site(self):
        site = self.headers.get("Sec-Fetch-Site")
        if site is not None:
            return site not in ("same-origin", "none")
        origin = self.headers.get("Origin")
        if not origin:
            return False  # not a browser (curl, a script), or one too old to say
        return urllib.parse.urlsplit(origin).netloc != self.headers.get("Host", "")

    def session_token(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        morsel = cookie.get(COOKIE)
        return morsel.value if morsel else None

    def logged_in(self):
        """Whether this request comes with a live login; it keeps that login
        going. Every /api request past the public ones asks this first, so
        login_id is this request's from then on."""
        self.login_id = session_id(self.session_token(), touch=True)
        return bool(self.login_id)

    def admin(self):
        """Whether this request's login has admin mode on."""
        return admin_on(self.login_id)

    def send(self, status, body=b"", ctype="text/plain; charset=utf-8", headers=(), csp=PAGE_CSP):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, status, obj, headers=()):
        body = json.dumps(obj).encode()
        self.send(status, body, "application/json", [("Cache-Control", "no-store"), *headers])

    def cookie_header(self, value, max_age=None):
        """The login cookie. Without max_age it's the browser session's, gone
        when the browser closes, so no login is kept from one visit to the
        next."""
        secure = "; Secure" if self.https() else ""
        age = f"; Max-Age={max_age}" if max_age is not None else ""
        return ("Set-Cookie",
                f"{COOKIE}={value}; Path=/{age}; HttpOnly; SameSite=Strict{secure}")

    def serve_static(self, name):
        parts = name.split("/")
        path = STATIC.joinpath(*parts)
        if (len(parts) > 2 or any(not p or p.startswith(".") for p in parts)
                or not path.is_file() or path.suffix not in STATIC_TYPES):
            return self.send(404, b"not found")
        self.serve_file(path, csp=PDF_WORKER_CSP if name == "vendor/pdfjs-worker.js" else PAGE_CSP)

    def serve_file(self, path, cache="no-cache", csp=PAGE_CSP):
        """A file with an ETag, so revalidating unchanged files costs a 304."""
        stat = path.stat()
        etag = f'"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.end_headers()
            return
        ctype = STATIC_TYPES.get(path.suffix.lower(), "application/octet-stream")
        self.send(200, path.read_bytes(), ctype, [("Cache-Control", cache), ("ETag", etag)], csp=csp)

    def settings_payload(self):
        if HOMELAB_MODE:
            env = read_env_file(HOMELAB_ENV)
            config = {k: env.get(k, "") for k in ("DOMAIN", "TZ", "URL_SCHEME", "TS_IP", "VAULT_HOST", "STORAGE_DIR")}
        else:
            # Standalone: adlerOS's .env as it is now (the helper changes it,
            # the welcome's compose folders say), else as compose handed it in.
            env = read_env_file(STANDALONE_ENV) if STANDALONE_ENV.is_file() else os.environ
            config = {k: env.get(k, "") for k in ("ADLEROS_HOST", "COMPOSE_ROOTS", "APPS_DIR", "TZ", "STORAGE_DIR")}
        return {
            "mode": MODE,
            "version": ADLEROS_VERSION,
            "name": display_name(),
            "searchUrl": search_url(),
            "wallpaper": {"selected": selected_wallpaper_id(), "options": wallpaper_options()},
            "config": config,
            "appCount": len(installed_apps()),
            "device": device_info(),
            "backups": backups_info(),  # a homelab's, or through Root (standalone)
            "actions": action_summary(load_actions()),
            "jobs": recent_jobs(),
            "passwordChanged": bool(load_settings().get("passwordHash")),
            "admin": self.admin(),
            "adminLeft": admin_left(self.login_id),
        }

    # --------------------------------------------------------------- GET

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        path, query = url.path, urllib.parse.parse_qs(url.query)
        if path == "/healthz":
            return self.send(200, b"ok")
        if path in ("/", "/index.html"):
            return self.serve_static("index.html")
        if path.startswith("/static/"):
            return self.serve_static(path[len("/static/"):])
        if path.startswith("/s/"):
            # A share link: no login, but only for those adlerOS answers at all.
            real = share_file(path[len("/s/"):])
            if not real:
                return self.send(404, b"This share link has run out or was stopped, or its file was moved.", csp="default-src 'none'")
            return self.send_file_stream(real, inline=False)
        if path == "/api/wallpaper":
            # The chosen one is public: the lock screen shows it too, blurred.
            # Any other is a picture in your storage, so only once you're in.
            wanted = query.get("id", [None])[0]
            if wanted and wanted != selected_wallpaper_id() and not self.logged_in():
                return self.send_json(401, {"error": "login required"})
            image = wallpaper_path(wanted or selected_wallpaper_id())
            return self.serve_file(image) if image else self.send(404, b"no such wallpaper")
        if path.startswith("/api/dock-icon/"):
            icon = dock_icon_path(path[len("/api/dock-icon/"):])
            if not icon:
                return self.send(404, b"no such icon")
            return self.serve_file(icon, csp=ICON_CSP)
        if path == "/api/session":
            return self.send_json(200, {"authenticated": self.logged_in()})
        if not path.startswith("/api/"):
            return self.send(404, b"not found")
        if not self.logged_in():
            return self.send_json(401, {"error": "login required"})

        if path == "/api/apps":
            apps = placed(installed_apps())
            status = app_status(apps)
            env = read_env_file(HOMELAB_ENV)
            return self.send_json(200, {"name": display_name(), "searchUrl": search_url(), "dock": dock_pins(),
                                        "folders": app_folders({a["id"] for a in apps}),
                                        "admin": self.admin(), "adminLeft": admin_left(self.login_id), "mode": MODE, "welcomed": bool(load_settings().get("welcomed")),
                                        "collections": collections(apps), "order": app_order(),
                                        "choices": collection_choices(),
                                        "host": {"tsIp": env.get("TS_IP", ""), "domain": env.get("DOMAIN", "")},
                                        "apps": [
                {"id": a["id"], "name": a["name"], "about": a["about"], "genre": a["genre"],
                 "url": a["url"], "hasIcon": a["icon"].startswith("di:") or a["url"].startswith("http"), "icon": a["icon"],
                 "imported": bool(a.get("imported")), "note": a.get("note", ""), "up": status[a["id"]],
                 "home": a.get("home"), "known": a.get("known", ""), "site": bool(a.get("site"))} for a in apps],
                "available": [{"id": a["id"], "name": a["name"], "about": a["about"], "genre": a["genre"],
                               "hasIcon": a["icon"].startswith("di:"), "icon": a["icon"],
                               "imported": bool(a.get("imported")), "store": bool(a.get("store"))}
                              for a in available_apps()]})
        if path.startswith("/api/icon/"):
            icon = app_icon(path[len("/api/icon/"):])
            if not icon:
                return self.send(404, b"no icon")
            ctype, data = icon
            return self.send(200, data, ctype, [("Cache-Control", "private, max-age=604800")], csp=ICON_CSP)
        if path == "/api/settings":
            return self.send_json(200, self.settings_payload())
        if path == "/api/terminal":
            return self.send_json(200, {"enabled": terminal_enabled(), "admin": self.admin(), "sessions": terminal_sessions()})
        if path.startswith("/api/terminal/") and path.endswith("/ws"):
            return self.terminal_connect(path[len("/api/terminal/"):-len("/ws")])
        if path.startswith("/api/files"):
            return self.files_get(path, query)
        if path.startswith("/api/notes/"):
            return self.notes_get(path[len("/api/notes/"):], query)
        if path.startswith("/api/music/"):
            return self.music_get(path[len("/api/music/"):], query)
        if path.startswith("/api/gallery/"):
            return self.gallery_get(path[len("/api/gallery/"):], query)
        if path.startswith("/api/podcasts/"):
            return self.podcasts_get(path[len("/api/podcasts/"):], query)
        if path.startswith("/api/books/"):
            return self.books_get(path[len("/api/books/"):], query)
        if path.startswith("/api/videos/"):
            return self.videos_get(path[len("/api/videos/"):], query)
        if path.startswith("/api/contacts/"):
            return self.contacts_get(path[len("/api/contacts/"):], query)
        if path.startswith("/api/iptv/"):
            return self.iptv_get(path[len("/api/iptv/"):], query)
        if path == "/api/car/places":
            return self.send_json(200, car_places())
        if path in ("/api/clock", "/api/phone"):
            return self.send_json(200, clock_get(SYNCED[path[5:]]))
        if path == "/api/standby/where":
            return self.send_json(200, standby_where(query.get("tz", [""])[0]))
        if path.startswith("/api/paperless/"):
            return self.documents_get(path[len("/api/paperless/"):], query)
        if path == "/api/maintenance":
            return self.send_json(200, maint_status())
        if path == "/api/maintenance/log":
            # One of a task's own logs, by its name: nothing else in that folder.
            task = MAINT_TASKS.get(query.get("task", [""])[0])
            name = query.get("file", [""])[0]
            logs = maint_logs(task[0]) if task else []
            log = next((p for p in logs if p.name == name), logs[0] if logs and not name else None)
            if not log:
                return self.send_json(404, {"error": "no such log"})
            size = log.stat().st_size
            with open(log, "rb") as f:
                f.seek(max(0, size - MAINT_LOG_LIMIT))
                text = f.read().decode("utf-8", "replace")
            return self.send_json(200, {"file": log.name, "text": text, "cut": size > MAINT_LOG_LIMIT, **maint_result(log)})
        if path.startswith("/api/calendar/"):
            return self.calendar_get(path[len("/api/calendar/"):], query)
        if path.startswith("/api/tasks/"):
            return self.tasks_get(path[len("/api/tasks/"):], query)
        if path.startswith("/api/frame/"):
            app = next((a for a in installed_apps() if a["id"] == path[len("/api/frame/"):]), None)
            if not app:
                return self.send_json(404, {"error": "no such app"})
            return self.send_json(200, frame_answer(app, self.headers.get("Host", ""), query.get("secure", ["0"])[0] == "1"))
        if path == "/api/notifications":
            items = load_notifications()[::-1]
            return self.send_json(200, {"items": items, "unread": sum(not n.get("read") for n in items)})
        if path == "/api/updates":
            images = image_updates()
            return self.send_json(200, {"checked": images is not None, "images": images or []})
        if path == "/api/widgets":
            return self.send_json(200, {"selected": selected_widgets(), "data": widget_data()})
        if path == "/api/jobs":
            return self.send_json(200, {"jobs": recent_jobs()})
        if path.startswith("/api/jobs/"):
            job = read_job(path[len("/api/jobs/"):])
            return self.send_json(200, job) if job else self.send_json(404, {"error": "no such job"})
        self.send(404, b"not found")

    # -------------------------------------------------------------- POST

    def read_json(self, limit=4096):
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return None
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if not 0 < length <= limit:
            return None
        try:
            body = json.loads(self.rfile.read(length))
        except ValueError:
            return None
        return body if isinstance(body, dict) else None

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if self.cross_site():
            return self.send_json(403, {"error": "only adlerOS's own page can do that"})
        if path == "/api/login":
            return self.login()
        if path == "/api/logout":
            token = self.session_token()
            if token:
                revoke(token)
            return self.send_json(200, {"ok": True}, [self.cookie_header("", 0)])
        if not path.startswith("/api/"):
            return self.send(404, b"not found")
        if not self.logged_in():
            return self.send_json(401, {"error": "login required"})
        # Saving a file from the editor is the one big body.
        body = self.read_json(TEXT_LIMIT * 2 + 4096 if path == "/api/files/text"
                              else 256 * 1024 if path.startswith("/api/files/")
                              else 2 * 1024 * 1024 if path.startswith("/api/music/")
                              else 64 * 1024 if path.startswith("/api/podcasts/")
                              else 64 * 1024 if path.startswith("/api/contacts/")
                              else 64 * 1024 if path.startswith("/api/iptv/")
                              else BOOK_TEXT_LIMIT if path == "/api/books/text"
                              else BOOK_COVER_LIMIT * 2 if path == "/api/books/cover"
                              else 32 * 1024 if path == "/api/car/places"
                              else 16 * 1024 if path == "/api/gallery/change"
                              else 128 * 1024 if path in ("/api/clock", "/api/phone") else 4096)
        if body is None:
            return self.send_json(400, {"error": "expected a JSON object"})
        if path == "/api/settings":
            return self.update_settings(body)
        if path == "/api/password":
            return self.change_password(body)
        if path == "/api/admin":
            return self.set_admin(body)
        if path.startswith("/api/files/"):
            _search_wake.set()  # it may change what search should find
            return self.files_post(path[len("/api/files/"):], body)
        if path.startswith("/api/notes/"):
            _search_wake.set()
            return self.notes_post(path[len("/api/notes/"):], body)
        if path.startswith("/api/music/"):
            return self.music_post(path[len("/api/music/"):], body)
        if path.startswith("/api/podcasts/"):
            return self.podcasts_post(path[len("/api/podcasts/"):], body)
        if path.startswith("/api/books/"):
            return self.books_post(path[len("/api/books/"):], body)
        if path.startswith("/api/videos/"):
            return self.videos_post(path[len("/api/videos/"):], body)
        if path.startswith("/api/contacts/"):
            return self.contacts_post(path[len("/api/contacts/"):], body)
        if path.startswith("/api/iptv/"):
            return self.iptv_post(path[len("/api/iptv/"):], body)
        if path == "/api/car/places":
            return self.send_json(200, car_places_set(body))
        if path.startswith("/api/paperless/"):
            return self.documents_post(path[len("/api/paperless/"):], body)
        if path == "/api/calendar/event":
            return self.calendar_post(body)
        if path == "/api/tasks/change":
            return self.tasks_post(body)
        if path == "/api/gallery/search":
            return self.gallery_search(body)
        if path == "/api/gallery/change":
            return self.gallery_change(body)
        if path in ("/api/clock", "/api/phone"):
            got = clock_set(body, SYNCED[path[5:]])
            return self.send_json(200, got) if got else self.send_json(400, {"error": "data: Clock's, and at: a time"})
        if path == "/api/terminal":
            return self.open_terminal(body)
        if path.startswith("/api/terminal/"):
            return self.terminal_request(path[len("/api/terminal/"):], body)
        if path == "/api/notifications":
            if body.get("read") == "all":
                update_notifications("read")
            elif body.get("clear") is True:
                update_notifications("clear")
            elif isinstance(body.get("clear"), list) and all(isinstance(i, str) for i in body["clear"]):
                update_notifications("clear", set(body["clear"]))
            else:
                return self.send_json(400, {"error": "expected {\"read\": \"all\"}, {\"clear\": true} or {\"clear\": [ids]}"})
            return self.send_json(200, {"ok": True})
        if path == "/api/maintenance/schedule":
            if not self.admin():
                return self.send_json(403, {"error": "admin mode is off", "admin": True})
            status, reply = set_maint_schedule(body.get("task"), body.get("schedule"))
            return self.send_json(status, reply)
        if path == "/api/actions":
            actions = load_actions()
            params, error = validate_action(body.get("action"), body.get("params"), actions)
            if error:
                return self.send_json(400, {"error": error})
            if needs_admin(actions[body["action"]], params) and not self.admin():
                return self.send_json(403, {"error": "admin mode is off", "admin": True})
            job, busy = queue_action(body["action"], params, actions)
            if busy:
                return self.send_json(409, {"error": "busy", "job": busy})
            return self.send_json(202, job)
        self.send(404, b"not found")

    def login(self):
        client = self.client()
        wait = lockout_remaining(client)
        if wait:
            return self.send_json(429, {"error": "too many attempts", "retryAfter": wait})
        body = self.read_json()
        password = body.get("password") if body else None
        if not isinstance(password, str) or len(password) > 200:
            return self.send_json(400, {"error": "expected {\"password\": ...}"})
        if not password_ok(password):
            record_failure(client)
            time.sleep(1)  # slows guessing; each request has its own thread
            return self.send_json(401, {"error": "wrong password"})
        with _auth_lock:
            _failures.pop(client, None)
        # This browser's login, if it's still going (another tab of it is
        # open, or you're back within SESSION_IDLE), carries on with its
        # admin mode: every tab shares the cookie. Else a new one.
        sid = session_id(self.session_token(), touch=True)
        return self.send_json(200, {"ok": True}, [self.cookie_header(new_session(sid or None))])

    def update_settings(self, body):
        changes = {}
        if "name" in body:
            name = body["name"]
            if not isinstance(name, str) or len(name) > 40 or not name.isprintable():
                return self.send_json(400, {"error": "name: up to 40 printable characters"})
            changes["name"] = name.strip()
        if "dock" in body:
            pins, installed = body["dock"], {a["id"] for a in installed_apps()}
            if not isinstance(pins, list) or len(pins) > DOCK_MAX_PINS or len(set(map(str, pins))) != len(pins):
                return self.send_json(400, {"error": f"dock: up to {DOCK_MAX_PINS} different apps"})
            if not all(isinstance(a, str) and (a in installed or a in BUILTIN_PINS) for a in pins):
                return self.send_json(400, {"error": "dock: only installed apps and adlerOS's own can be pinned"})
            changes["dock"] = pins
        if "folders" in body:
            # Every folder at once: {id: {name, collection, apps}}; an app in
            # one folder at most.
            folders, ids = body["folders"], {a["id"] for a in installed_apps()}
            choices = {c["id"] for c in collection_choices()}
            seen, ok = set(), isinstance(folders, dict) and len(folders) <= 60
            for fid, f in folders.items() if ok else []:
                apps = f.get("apps") if isinstance(f, dict) else None
                name = f.get("name") if isinstance(f, dict) else None
                ok = (isinstance(fid, str) and bool(FOLDER_ID.fullmatch(fid)) and isinstance(name, str)
                      and 0 < len(name.strip()) <= 30 and name.isprintable() and f.get("collection") in choices
                      and isinstance(apps, list) and 0 < len(apps) <= 100 and len(set(map(str, apps))) == len(apps)
                      and all(isinstance(a, str) and a in ids and a not in seen for a in apps))
                if not ok:
                    break
                seen |= set(apps)
            if not ok:
                return self.send_json(400, {"error": "folders: {id: {name: up to 30 characters, collection, apps: installed apps, each in one folder}}"})
            changes["folders"] = {fid: {"name": f["name"].strip(), "collection": f["collection"], "apps": f["apps"]}
                                  for fid, f in folders.items()}
        if "order" in body:
            # One or more collections' new arrangement, merged into the rest.
            # A folder takes its place as "folder:<id>".
            order = body["order"]
            folder_ids = set(changes["folders"] if "folders" in changes else app_folders())
            # adlerOS's own apps too: the home screen's first page is theirs.
            ids = {a["id"] for a in installed_apps()} | {f"folder:{f}" for f in folder_ids} | set(BUILTIN_PINS)
            if (not isinstance(order, dict) or not order or len(order) > 50
                    or not all(isinstance(c, str) and re.fullmatch(r"[a-z0-9-]{1,40}", c) for c in order)
                    or not all(isinstance(v, list) and len(v) <= 200 and len(set(map(str, v))) == len(v)
                               and all(isinstance(a, str) and a in ids for a in v) for v in order.values())):
                return self.send_json(400, {"error": "order: {collection: [installed app ids]}"})
            changes["order"] = {**app_order(), **order}
        if "widgets" in body:
            chosen, catalog = body["widgets"], widget_catalog()
            if (not isinstance(chosen, list) or len(chosen) > catalog["max"]
                    or not all(isinstance(w, str) and w in catalog["ids"] for w in chosen)
                    or len(set(chosen)) != len(chosen)):
                return self.send_json(400, {"error": f"widgets: up to {catalog['max']} different widgets"})
            changes["widgets"] = chosen
        if "searchUrl" in body:
            if not valid_search_url(body["searchUrl"]):
                return self.send_json(400, {"error": "web search: an http(s) address containing {QUERY}"})
            changes["searchUrl"] = body["searchUrl"]
        if "wallpaper" in body:
            if not wallpaper_path(body["wallpaper"]):
                return self.send_json(400, {"error": "no such wallpaper"})
            changes["wallpaper"] = body["wallpaper"]
        if "place" in body:
            # {"app": id, "collection": c}: the app shows in c from now on;
            # null (or its own collection) puts it back.
            place, apps = body["place"], {a["id"]: a for a in installed_apps()}
            choices = {c["id"] for c in collection_choices()}
            if (not isinstance(place, dict) or place.get("app") not in apps
                    or not (place.get("collection") is None or place.get("collection") in choices)):
                return self.send_json(400, {"error": "place: {app: an installed app, collection: one of the collections, or null}"})
            mine = placements()
            if place["collection"] in (None, apps[place["app"]]["genre"]):
                mine.pop(place["app"], None)
            else:
                mine[place["app"]] = place["collection"]
            changes["placed"] = mine
            # Out of any folder of where it was (a folder lives in one collection).
            if "folders" not in body:
                folders = app_folders()
                for f in folders.values():
                    if place["app"] in f["apps"]:
                        f["apps"].remove(place["app"])
                changes["folders"] = {k: f for k, f in folders.items() if f["apps"]}
        if "welcomed" in body:
            # The first-run welcome: seen (or skipped), so it doesn't come back.
            if not isinstance(body["welcomed"], bool):
                return self.send_json(400, {"error": "welcomed: true or false"})
            changes["welcomed"] = body["welcomed"]
        if not changes:
            return self.send_json(400, {"error": "nothing to change"})
        save_settings(changes)
        return self.send_json(200, {"ok": True})

    def change_password(self, body):
        client = self.client()
        wait = lockout_remaining(client)
        if wait:
            return self.send_json(429, {"error": "too many attempts", "retryAfter": wait})
        current, new = body.get("current"), body.get("new")
        if not isinstance(current, str) or not isinstance(new, str):
            return self.send_json(400, {"error": "expected current and new"})
        if not password_ok(current):
            record_failure(client)
            time.sleep(1)
            return self.send_json(401, {"error": "wrong password"})
        if not 8 <= len(new) <= 200:
            return self.send_json(400, {"error": "the new password needs 8 to 200 characters"})
        save_settings({"passwordHash": hash_password(new)})
        # Every other login is now signed with the old key; this one carries
        # on (signed again, the same login: its admin mode stays).
        return self.send_json(200, {"ok": True}, [self.cookie_header(new_session(self.login_id))])

    # ---------------------------------------------------------- files

    def files_get(self, path, query):
        on = places_on()
        if not on:
            return self.send_json(404, {"error": "no storage folder is mounted"})
        if path == "/api/files/trash":
            return self.send_json(200, {"items": trash_items()})
        if path == "/api/files/search":
            q = query.get("q", [""])[0]
            return self.send_json(200, search_files(q[:200]))
        if path == "/api/files/tasks":
            with _tasks_lock:
                return self.send_json(200, {"tasks": list(TASKS.values())})
        rel = query.get("path", ["/"])[0]
        # Each place, and where it is on the machine (for Copy location): none if unknown.
        places = [{"place": p, "name": PLACE_LABELS[p], "host": place_host(p) or None} for p in on]
        if path == "/api/files":
            if rel.strip("/") == "":
                entries = [{"name": PLACE_LABELS[p], "dir": True, "size": None, "mtime": None, "kind": "folder",
                            "link": False, "outside": False, "place": p} for p in on]
                return self.send_json(200, {"path": "/", "place": None, "places": places, "entries": entries,
                                            "writable": False, "admin": self.admin()})
            place, real = locate(rel)
            if not real or not real.is_dir():
                return self.send_json(404, {"error": "no such folder"})
            try:
                entries = list_folder(place, real)
            except OSError as e:
                return self.send_json(403, {"error": f"can't read it: {e.strerror}"})
            shared = share_paths()
            if shared:
                here = place_path(place, real)
                for entry in entries:
                    until = shared.get(f"{here}/{entry['name']}")
                    if until and not entry["dir"]:
                        entry["shared"] = until  # Stop sharing, in its menu
            return self.send_json(200, {"path": place_path(place, real), "place": place, "places": places,
                                        "entries": entries, "writable": place in WRITABLE or root_writes(self.login_id),
                                        "admin": self.admin(), "rootAllowed": terminal_enabled()})
        if path == "/api/files/zip":
            place, real = locate(rel)
            if not real or not real.is_dir():
                return self.send_json(404, {"error": "no such folder"})
            return self.send_zip(place, real)
        place, real = locate(rel)
        if not real or not real.is_file():
            return self.send_json(404, {"error": "no such file"})
        if path == "/api/files/text":
            st = real.stat()
            if st.st_size > TEXT_LIMIT:
                return self.send_json(413, {"error": "too big to edit here (over 2 MB); download it instead"})
            try:
                text = real.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                return self.send_json(415, {"error": "not a text file (or not UTF-8)"})
            return self.send_json(200, {"path": place_path(place, real), "place": place, "text": text,
                                        "mtime": st.st_mtime, "writable": place in WRITABLE or root_writes(self.login_id)})
        if path == "/api/files/raw":
            return self.send_file_stream(real, inline=query.get("inline", ["0"])[0] == "1")
        return self.send(404, b"not found")

    def send_file_stream(self, real, inline):
        """A file, streamed; Range requests (seeking in a video) work. Inline
        only for types that can't run code."""
        size = real.stat().st_size
        ctype = INLINE_TYPES.get(real.suffix.lower()) if inline else None
        start, end = 0, size - 1
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if match and size:
            a, b = match.groups()
            start = int(a) if a else max(0, size - int(b or 0))
            end = min(size - 1, int(b)) if a and b else size - 1
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
        self.send_response(206 if match and size else 200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(max(0, end - start + 1)))
        self.send_header("Accept-Ranges", "bytes")
        if match and size:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        quoted = urllib.parse.quote(real.name)
        self.send_header("Content-Disposition", f"{'inline' if ctype else 'attachment'}; filename*=UTF-8''{quoted}")
        # PDFs keep the browser's viewer; everything else can't run anything.
        self.send_header("Content-Security-Policy", "default-src 'none'" if real.suffix.lower() == ".pdf" else "default-src 'none'; img-src 'self'; media-src 'self'; sandbox")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "private, no-cache")
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(real, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1024 * 1024, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def send_zip(self, place, folder):
        """A folder and everything in it as one .zip (Download as zip), packed
        as it's sent: nothing is written here first, so a big folder starts
        downloading at once. Its length isn't known, so the connection closes
        at the end. Whatever can't be read is named in a note inside."""
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        quoted = urllib.parse.quote(f"{folder.name}.zip")
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quoted}")
        self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        if self.command == "HEAD":
            return
        unread = []
        try:
            with zipfile.ZipFile(self.wfile, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as zf:
                for arc, real in zip_members(place, folder):
                    try:
                        info = zipfile.ZipInfo.from_file(real, arc, strict_timestamps=False)
                        if info.is_dir():
                            zf.writestr(info, b"")
                            continue
                        info.compress_type = zipfile.ZIP_DEFLATED
                        info._compresslevel = 1 if real.suffix.lower() in ZIP_SQUEEZED else 6
                        with open(real, "rb") as src, zf.open(info, "w") as dest:
                            shutil.copyfileobj(src, dest, 1024 * 1024)
                    except ConnectionError:
                        raise  # the browser stopped the download
                    except OSError as e:
                        unread.append(f"{arc}: {e.strerror or e}")
                if unread:
                    zf.writestr(f"{folder.name}/(adlerOS) couldn't read these.txt",
                                "These couldn't be read, so they aren't in this zip:\n\n" + "\n".join(unread) + "\n")
        except OSError:
            return  # the browser went away mid-download

    def root_refused(self):
        """Sends why Root can't change right now (and says so), else False."""
        if not self.admin():
            self.send_json(403, {"error": "Root is read-only. Switch admin mode on (Settings) to change it.", "admin": True})
            return True
        if not terminal_enabled():
            self.send_json(403, {"error": "Root is read-only on this machine: changing it needs ADLEROS_TERMINAL=on, like the terminal."})
            return True
        return False

    def root_change(self, op, **details):
        """A change in Root, done by the helper: the page waits for the job."""
        if self.root_refused():
            return None
        job, error = root_request(op, **details)
        if error:
            return self.send_json(409, {"error": error})
        return self.send_json(202, {"ok": True, "job": job})

    # Luna: its vaults, a vault's index, search in it, renames that keep
    # links working.
    def notes_get(self, what, query):
        if not places_on():
            return self.send_json(404, {"error": "no storage folder is mounted"})
        if what == "vaults":
            current = load_settings().get("vault")
            found = vault_list()
            return self.send_json(200, {"vaults": [{"path": v, "name": v.rstrip("/").rsplit("/", 1)[-1], "default": v == default_vault()}
                                                   for v in found],
                                        "current": current if current in found else (found[0] if found else None)})
        vault = query.get("vault", [""])[0]
        if what == "index":
            index = vault_index(vault)
            return self.send_json(200, index) if index else self.send_json(404, {"error": "no such vault"})
        if what == "search":
            return self.send_json(200, {"hits": vault_search(vault, query.get("q", [""])[0][:200])})
        return self.send_json(404, {"error": "not found"})

    def notes_post(self, what, body):
        if not places_on():
            return self.send_json(404, {"error": "no storage folder is mounted"})
        if what == "rename":
            vault, old, new = body.get("vault"), body.get("from"), body.get("to")
            if not all(isinstance(x, str) and 0 < len(x) < 2000 for x in (vault, old, new)):
                return self.send_json(400, {"error": "expected vault, from and to"})
            result = vault_rename(vault, old, new, links=body.get("links") is not False)
            return self.send_json(200 if result.get("ok") else 409, result)
        if what == "vaults":
            # {"use": path}, {"add": path}, {"remove": path}, or {"create": {"in": folder, "name": name}}.
            saved = [v for v in load_settings().get("vaults") or [] if isinstance(v, str)]
            if "create" in body:
                c = body["create"] if isinstance(body["create"], dict) else {}
                place, parent = locate(c.get("in", ""))
                if not parent or not parent.is_dir() or place not in WRITABLE or not good_name(c.get("name")):
                    return self.send_json(400, {"error": "a folder in your Desktop or User, and a name without /"})
                real = parent / c["name"]
                if real.exists():
                    return self.send_json(409, {"error": "there's one by that name already"})
                (real / ".obsidian").mkdir(parents=True)  # a vault to Obsidian too
                body = {"add": place_path(place, real), "use": True}
            path = body.get("add") or body.get("remove") or body.get("use")
            if not isinstance(path, str):
                return self.send_json(400, {"error": "expected a vault"})
            if body.get("add"):
                place, real = locate(path)
                if not real or not real.is_dir():
                    return self.send_json(400, {"error": "that isn't a folder"})
                path = place_path(place, real)
                saved = [*[v for v in saved if v != path], path][-20:]
                save_settings({"vaults": saved, **({"vault": path} if body.get("use") else {})})
            elif body.get("remove"):
                save_settings({"vaults": [v for v in saved if v != path]})  # the folder itself stays
            else:
                if path not in vault_list():
                    return self.send_json(400, {"error": "not one of your vaults"})
                save_settings({"vault": path})
            return self.send_json(200, {"ok": True, "vault": path})
        return self.send_json(404, {"error": "not found"})

    # Music: the library, a song's tags, cover and lyrics, an .m3u8 anywhere,
    # plays, and playlists to make, change and delete.
    def music_get(self, what, query):
        if what == "stations":
            # looking: logos are being looked for (Music asks again soon).
            looking = radio_logos_soon()
            return self.send_json(200, {"stations": radio_listed(), "looking": looking})
        if what.startswith("station/"):
            return self.radio_get(what[len("station/"):])
        if not places_on():
            return self.send_json(404, {"error": "no storage folder is mounted"})
        item = query.get("id", [""])[0]
        if what == "navidrome":
            # Whether Music is connected to Navidrome (and if not, why not),
            # with its stars and plays brought over.
            status = navidrome_sync()
            return self.send_json(200, {**status, "favorites": music_favorites()["songs"], "counts": music_counts(music_plays())})
        if what == "library":
            lib = music_library()
            if lib["songs"] is None:
                return self.send_json(200, {"scanning": True, "done": lib["done"], "total": lib["total"], "dir": lib["dir"]})
            plays = music_plays()
            body = json.dumps({"dir": lib["dir"], "found": bool(lib["top"]), "songs": lib["songs"], "playlists": lib["playlists"],
                               "scanning": lib["scanning"], "plays": {**plays, "counts": music_counts(plays)},
                               "favorites": music_favorites()["songs"]}, separators=(",", ":")).encode()
            headers = [("Cache-Control", "no-store"), ("Vary", "Accept-Encoding")]
            if "gzip" in self.headers.get("Accept-Encoding", ""):
                body = gzip.compress(body, 6)
                headers.append(("Content-Encoding", "gzip"))
            return self.send(200, body, "application/json", headers)
        if what == "track":
            song = music_track(item)
            return self.send_json(200, song) if song else self.send_json(404, {"error": "not a song adlerOS can play"})
        if what == "playlist":
            place, real = locate(query.get("path", [""])[0])
            if not real or not real.is_file() or real.suffix.lower() not in PLAYLIST_SUFFIXES:
                return self.send_json(404, {"error": "no such playlist"})
            lib = music_library()
            known = {s["id"]: s for s in lib["songs"] or []}
            found = music_playlist(real, music_dir()[1], None)
            extra = {i: t for i in found["items"] if i not in known for t in [music_track(i)] if t}
            return self.send_json(200, {**found, "items": [i for i in found["items"] if i in known or i in extra], "songs": extra})
        real, _ = music_item(item)
        if not real or real.suffix.lower() not in MUSIC_SUFFIXES:
            return self.send_json(404, {"error": "no such song"})
        if what == "cover":
            found = music_cover(real)
            if not found:
                return self.send(404, b"no cover")
            return self.send(200, found[1], found[0], [("Cache-Control", "private, max-age=604800")], csp="default-src 'none'; sandbox")
        if what == "lyrics":
            return self.send_json(200, music_lyrics(real) or {"text": None})
        return self.send_json(404, {"error": "not found"})

    def radio_get(self, what):
        sid, _, part = what.partition("/")
        st = next((x for x in radio_stations() if x["id"] == sid), None)
        if not st:
            return self.send_json(404, {"error": "no such station"})
        if part == "now":
            now = _radio_now.get(sid) or {}
            return self.send_json(200, {"title": now.get("title") if time.time() - now.get("at", 0) < 600 else None})
        if part == "logo":
            path, ctype = radio_logo_file(sid)
            if not path:
                return self.send(404, b"no logo")
            # Asked for by its version (?v=), so it can be kept a long time.
            return self.send(200, path.read_bytes(), ctype, [("Cache-Control", "private, max-age=2592000")], csp="default-src 'none'; sandbox")
        if part == "check":
            # Why one didn't play: an HLS stream (the browser's to play), or the station's answer.
            try:
                r, at = radio_open(st["url"])
                r.close()
                return self.send_json(200, {"ok": True, "at": at})
            except LookupError as e:
                # Through Live TV's relay, signed: the page plays sound only from here.
                return self.send_json(200, {"ok": False, "hls": iptv_via(str(e))})
            except urllib.error.HTTPError as e:
                return self.send_json(200, {"ok": False, "error": f"the station said {e.code}"})
            except (OSError, ValueError) as e:
                return self.send_json(200, {"ok": False, "error": f"can't reach it ({e})"})
        if part != "stream":
            return self.send_json(404, {"error": "not found"})
        try:
            r, _ = radio_open(st["url"])
        except LookupError as e:
            # An HLS stream: the browser plays it itself, if it can.
            return self.send_json(415, {"error": "an HLS stream", "hls": iptv_via(str(e))})
        except urllib.error.HTTPError as e:
            return self.send_json(502, {"error": f"the station said {e.code}"})
        except (OSError, ValueError) as e:
            return self.send_json(502, {"error": f"can't reach the station ({e})"})
        with r:
            ctype = (r.headers.get("Content-Type") or "audio/mpeg").split(";")[0].strip().lower()
            if not ctype.startswith(("audio/", "application/ogg", "video/")):
                ctype = "audio/mpeg"
            try:
                every = int(r.headers.get("icy-metaint") or 0)
            except ValueError:
                every = 0
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Connection", "close")
            self.end_headers()
            if self.command == "HEAD":
                return
            # The sound to the browser; every so many bytes (icy-metaint) a
            # block of what's on now, kept here and left out of the sound.
            try:
                while True:
                    if every:
                        audio = r.read(every)
                        if not audio:
                            break
                        self.wfile.write(audio)
                        size = r.read(1)
                        if not size:
                            break
                        meta = r.read(size[0] * 16) if size[0] else b""
                        title = radio_title(meta) if meta else None
                        if title is not None:
                            _radio_now[sid] = {"title": title, "at": time.time()}
                    else:
                        chunk = r.read(32 * 1024)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass

    def radio_post(self, body):
        """Stations added (from files' text, a file in your storage, an
        address), renamed or removed."""
        if not isinstance(body, dict):
            return self.send_json(400, {"error": "a JSON object"})
        if "remove" in body:
            with _radio_lock:
                stations = radio_stations()
                kept = [x for x in stations if x["id"] != body["remove"]]
                radio_save(kept)
            if len(kept) < len(stations):
                radio_logo_forget(body["remove"])
            return self.send_json(200 if len(kept) < len(stations) else 404, {"stations": radio_listed(kept)})
        if "rename" in body:
            name = str(body.get("name") or "").strip()[:80]
            if not name:
                return self.send_json(400, {"error": "a name"})
            with _radio_lock:
                stations = radio_stations()
                for x in stations:
                    if x["id"] == body["rename"]:
                        x["name"] = name
                radio_save(stations)
            radio_logo_forget(body["rename"], logo=False)
            return self.send_json(200, {"stations": radio_listed(stations), "looking": radio_logos_soon()})
        if "order" in body and isinstance(body["order"], list):
            with _radio_lock:
                stations = radio_stations()
                rank = {sid: i for i, sid in enumerate(body["order"]) if isinstance(sid, str)}
                stations.sort(key=lambda x: rank.get(x["id"], len(rank)))
                radio_save(stations)
            return self.send_json(200, {"stations": radio_listed(stations)})
        found, problems = [], []
        for f in body.get("files") or []:
            if not isinstance(f, dict) or not isinstance(f.get("text"), str):
                continue
            name = str(f.get("name") or "")[:200]
            try:
                got = radio_parse(f["text"][:256 * 1024], name)
            except ValueError as e:
                problems.append(f"{name}: {e}")
                continue
            if not got:
                problems.append(f"{name}: no station's address in it")
            found += got
        if isinstance(body.get("path"), str):
            place, real = locate(body["path"])
            if not real or not real.is_file() or real.suffix.lower() not in RADIO_FILE_TYPES:
                return self.send_json(404, {"error": "no such station file"})
            try:
                if real.stat().st_size > 256 * 1024:
                    raise ValueError("too big for a station's file")
                got = radio_parse(real.read_text("utf-8", "replace"), real.name)
            except (OSError, ValueError) as e:
                return self.send_json(400, {"error": str(e)})
            if not got:
                return self.send_json(400, {"error": f"{real.name} has no station's address in it"})
            found += got
        if body.get("url") is not None:
            url = radio_url(str(body.get("url")))
            if not url:
                return self.send_json(400, {"error": "an http:// or https:// address"})
            found.append((str(body.get("name") or "").strip()[:80], url))
        if not found:
            return self.send_json(400, {"error": "; ".join(problems) or "no stations in that"})
        added, already = radio_add(found)
        # Already there: the ones a file named, for playing straight away.
        urls = [u for _, u in found]
        listed = radio_listed()
        named = [x for x in listed if x["url"] in urls]
        return self.send_json(200, {"added": added, "already": already, "stations": listed, "named": named, "problems": problems,
                                    "looking": radio_logos_soon()})

    def music_post(self, what, body):
        if what == "stations":
            return self.radio_post(body)
        if not places_on():
            return self.send_json(404, {"error": "no storage folder is mounted"})
        if what in ("played", "playing"):
            real, sid = music_item(body.get("id"))
            if not real:
                return self.send_json(404, {"error": "no such song"})
            if what == "played":
                music_played(sid)
            navidrome_scrobble(sid, played=what == "played")
            return self.send_json(200, {"ok": True})
        if what == "played-list":
            kind, key = body.get("kind"), body.get("key")
            if kind not in ("album", "playlist", "station") or not isinstance(key, str) or not 0 < len(key) <= 1000 \
                    or (kind == "station" and not re.fullmatch(r"[0-9a-f]{1,32}", key)):
                return self.send_json(400, {"error": "an album, a playlist or a station, by its key"})
            music_played_list(kind, key)
            return self.send_json(200, {"ok": True})
        if what == "favorite":
            real, sid = music_item(body.get("id"))
            if not real or sid.startswith("/"):
                return self.send_json(404, {"error": "only songs in your music folder can be favorites"})
            music_favorite(sid, bool(body.get("on")))
            return self.send_json(200, {"ok": True})
        if what != "playlists":
            return self.send_json(404, {"error": "not found"})
        virtual, top = music_dir()
        lib = music_library()
        songs = {s["id"]: s for s in lib["songs"] or []}
        if "delete" in body:
            real, place = self.music_list_file(body.get("delete"), virtual)
            if not real:
                return self.send_json(404, {"error": "no such playlist"})
            to_trash(place, real)
            with _music_lock:
                _music["playlists"] = [p for p in _music["playlists"] if p["id"] != body["delete"]]
                _music["at"] = 0
            return self.send_json(200, {"ok": True})
        save = body.get("save") if isinstance(body.get("save"), dict) else None
        if not save or not isinstance(save.get("items"), list) or not all(isinstance(i, str) for i in save["items"]):
            return self.send_json(400, {"error": "expected {save: {id, name, items}} or {delete: id}"})
        name = save.get("name")
        if not good_name(name) or len(name) > 200:
            return self.send_json(400, {"error": "a name, without /"})
        if save.get("id"):
            real, place = self.music_list_file(save["id"], virtual)
            if not real:
                return self.send_json(404, {"error": "no such playlist"})
            if name != real.stem:
                moved = real.with_name(name + real.suffix)
                if moved.exists():
                    return self.send_json(409, {"error": "there's a playlist by that name already"})
                real.rename(moved)
                real = moved
        else:
            if not top:
                return self.send_json(404, {"error": f"there's no music folder ({virtual})"})
            real = top / f"{name}.m3u8"
            if real.exists():
                return self.send_json(409, {"error": "there's a playlist by that name already"})
        write_playlist(real, save["items"][:20000], songs)
        found = music_playlist(real, top, None)
        with _music_lock:
            _music["playlists"] = [*[p for p in _music["playlists"] if p["id"] not in (found["id"], save.get("id"))], found]
            _music["at"] = 0
        return self.send_json(200, found)

    # Gallery: what it asks Immich, passed on (the key stays here).
    # ------------------------------------------------------------- books

    def books_get(self, what, query):
        q = lambda k: query.get(k, [""])[0]
        if what == "list":
            where, root = books_dir()
            books = books_list()
            items = books_abs_items(fresh=q("fresh") == "1")
            if items is not None:
                matched, only = books_abs_match(books, items)
                state = books_state()
                for b in books:
                    it = matched.get(b["id"])
                    if it:
                        b["abs"] = it["absId"]
                        if it["absAt"] > (b.get("at") or 0) + 5:
                            b["pct"], b["at"] = it["pct"], it["absAt"]
                for it in only:
                    book_id = f"abs:{it['absId']}"
                    seen = state.get(book_id) or {}
                    newer = it["absAt"] > (seen.get("at") or 0) + 5
                    books.append({"id": book_id, "abs": it["absId"], "title": it["title"] or posixpath.splitext(it["name"])[0], "author": it["author"],
                                  "kind": it["kind"], "size": it["size"], "added": it["added"], "cover": True, "remote": True,
                                  "text": False, "pct": it["pct"] if newer else seen.get("pct") or 0, "at": it["absAt"] if newer else seen.get("at") or 0})
            return self.send_json(200, {"dir": where, "found": bool(root) or bool(items), "books": books, "online": items is not None})
        if what == "status":
            return self.send_json(200, pods_status())
        if what == "cover" and q("id").startswith("abs:") and ABS_ID_RE.match(q("id")[4:]):
            cached = BOOKS_ABS_DIR / f"{q('id')[4:]}.jpg"
            if not cached.is_file():
                try:
                    with abs_open(f"/api/items/{q('id')[4:]}/cover", {"format": "jpeg", "width": 600}, timeout=20) as r:
                        data = r.read(BOOK_COVER_LIMIT * 4)
                    if not data.startswith(b"\xff\xd8"):
                        raise ValueError("not a JPEG")
                    BOOKS_ABS_DIR.mkdir(parents=True, exist_ok=True)
                    write_private(cached, "")
                    cached.write_bytes(data)
                except (OSError, ValueError, LookupError):
                    return self.send(404, b"no cover")
            return self.send(200, cached.read_bytes(), "image/jpeg", [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)
        real = book_path(q("id"))
        if not real:
            return self.send_json(404, {"error": "no such book"})
        if what == "file":
            return self.send_file_stream(real, inline=True)
        if what == "info":
            seen = books_state().get(q("id")) or {}
            out = {"id": q("id"), "kind": real.suffix.lower()[1:], "pos": seen.get("pos"), "pct": seen.get("pct") or 0, "view": seen.get("view")}
            abs_id = q("abs") if ABS_ID_RE.match(q("abs")) else None
            if abs_id:
                # Read on (in Audiobookshelf, or on another device) since: from there.
                try:
                    prog = abs_json(f"me/progress/{abs_id}", timeout=6)
                except (OSError, ValueError, LookupError):
                    prog = {}
                at = (prog.get("lastUpdate") or 0) / 1000
                pct = prog.get("ebookProgress")
                if isinstance(pct, (int, float)) and at > (seen.get("at") or 0) + 5 and abs(pct - (seen.get("pct") or 0)) > 0.002:
                    loc = str(prog.get("ebookLocation") or "")
                    out["jump"] = {"pct": max(0.0, min(1.0, float(pct))), **({"page": int(loc)} if loc.isdigit() else {})}
            if out["kind"] == "epub":
                book = epub_book(real)
                if not book:
                    return self.send_json(422, {"error": "This EPUB can't be opened (it's damaged, or not an EPUB)."})
                out.update(title=book["title"], author=book["author"], sections=[s["chars"] for s in book["sections"]],
                           hrefs=[s["href"] for s in book["sections"]], toc=book["toc"], rtl=book.get("rtl", False))
            return self.send_json(200, out)
        if what == "section":
            try:
                n = int(q("n"))
            except ValueError:
                return self.send_json(400, {"error": "n: a number"})
            html = epub_section(q("id"), real, n) if real.suffix.lower() == ".epub" else None
            if html is None:
                return self.send_json(404, {"error": "no such chapter"})
            return self.send_json(200, {"html": html}, [("Cache-Control", "private, max-age=3600")])
        if what == "res":
            found = epub_resource(real, q("p")) if real.suffix.lower() == ".epub" else None
            if not found:
                return self.send(404, b"no such picture")
            return self.send(200, found[1], found[0], [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)
        if what == "cover":
            cached = BOOKS_CACHE / f"{book_key(real)}.jpg"
            if cached.is_file():
                return self.send(200, cached.read_bytes(), "image/jpeg", [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)
            book = epub_book(real) if real.suffix.lower() == ".epub" else None
            found = epub_resource(real, book["cover"]) if book and book.get("cover") else None
            if not found:
                return self.send(404, b"no cover yet")
            return self.send(200, found[1], found[0], [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)
        if what == "text":
            cached = BOOKS_CACHE / f"{book_key(real)}.json"
            if not cached.is_file():
                return self.send_json(404, {"error": "not taken out yet"})
            body = cached.read_bytes()
            headers = [("Cache-Control", "no-store"), ("Vary", "Accept-Encoding")]
            if "gzip" in self.headers.get("Accept-Encoding", ""):
                body = gzip.compress(body, 5)
                headers.append(("Content-Encoding", "gzip"))
            return self.send(200, body, "application/json", headers)
        return self.send(404, b"not found")

    def books_post(self, what, body):
        if what == "connect":
            token = body.get("token")
            if token is not None and not isinstance(token, str):
                return self.send_json(400, {"error": "token: text"})
            got = pods_connect((token or "").strip())
            _books_abs.update(at=0)
            return self.send_json(200, got)
        book_id = body.get("id")
        real = book_path(book_id)
        if not real:
            return self.send_json(404, {"error": "no such book"})
        if what == "progress":
            pos = body.get("pos")
            pct = body.get("pct")
            if not isinstance(pos, dict) or len(json.dumps(pos)) > 400 or not isinstance(pct, (int, float)):
                return self.send_json(400, {"error": "pos and pct"})
            view = body.get("view") if body.get("view") in ("book", "text") else None
            books_save_state(book_id, {"pos": pos, "pct": max(0, min(1, float(pct))), **({"view": view} if view else {})})
            abs_id = body.get("abs")
            if isinstance(abs_id, str) and ABS_ID_RE.match(abs_id) and abs_conn()[1]:
                page = pos.get("page") if real.suffix.lower() == ".pdf" and isinstance(pos.get("page"), int) else None
                threading.Thread(target=books_abs_send, args=(abs_id, float(pct), page), daemon=True).start()
            return self.send_json(200, {"ok": True})
        BOOKS_CACHE.mkdir(parents=True, exist_ok=True)
        if what == "cover":
            try:
                data = base64.b64decode(str(body.get("jpeg") or ""), validate=True)
            except ValueError:
                return self.send_json(400, {"error": "jpeg: base64"})
            if not data.startswith(b"\xff\xd8") or len(data) > BOOK_COVER_LIMIT:
                return self.send_json(400, {"error": "jpeg: a JPEG, under 600 KB"})
            write_private(BOOKS_CACHE / f"{book_key(real)}.jpg", "")  # made private, then filled
            (BOOKS_CACHE / f"{book_key(real)}.jpg").write_bytes(data)
            return self.send_json(200, {"ok": True})
        if what == "text":
            pages = body.get("pages")
            if not isinstance(pages, list) or not all(isinstance(x, str) for x in pages) or len(pages) > 20000:
                return self.send_json(400, {"error": "pages: each page's words"})
            write_private(BOOKS_CACHE / f"{book_key(real)}.json", json.dumps({"pages": pages}, ensure_ascii=False, separators=(",", ":")))
            return self.send_json(200, {"ok": True})
        return self.send(404, b"not found")

    # ---------------------------------------------------------- podcasts

    def podcasts_get(self, what, query):
        q = lambda k: query.get(k, [""])[0]
        if what == "status":
            return self.send_json(200, pods_status())
        if what == "library":
            if q("source") != "local" and pods_status().get("ok"):
                try:
                    return self.send_json(200, {"source": "abs", **abs_library()})
                except (urllib.error.HTTPError, OSError, ValueError, LookupError) as e:
                    return self.send_json(502, {"error": abs_error(e)})
            return self.send_json(200, {"source": "local", **pods_local_library()})
        if what == "item":
            item_id = q("id")
            if ABS_ID_RE.match(item_id):
                try:
                    return self.send_json(200, abs_item(item_id))
                except (urllib.error.HTTPError, OSError, ValueError, LookupError) as e:
                    return self.send_json(404 if isinstance(e, urllib.error.HTTPError) and e.code == 404 else 502, {"error": abs_error(e)})
            item = pods_local_item(item_id)
            return self.send_json(200, item) if item else self.send_json(404, {"error": "no such book or podcast"})
        if what == "cover":
            try:
                width = max(64, min(1200, int(q("w") or 400)))
            except ValueError:
                width = 400
            found = pods_cover(q("id"), width)
            if not found:
                return self.send(404, b"no picture")
            return self.send(200, found[1], found[0], [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)
        if what == "file":
            real = pods_local_file(q("id"), q("f"))
            if not real:
                return self.send(404, b"no such file")
            return self.send_file_stream(real, inline=True)
        if what == "abs":
            path = q("path")
            if not ABS_FILE_RE.match(path):
                return self.send(400, b"not a book's file")
            return self.podcasts_stream(path)
        if what == "search":
            term = q("q").strip()[:200]
            if not term:
                return self.send_json(200, {"results": []})
            try:
                found = abs_json("search/podcast", {"term": term}, timeout=30)
            except (urllib.error.HTTPError, OSError, ValueError, LookupError) as e:
                return self.send_json(502, {"error": abs_error(e)})
            rows = found if isinstance(found, list) else found.get("results") or []
            return self.send_json(200, {"results": [{"title": r.get("title") or "", "author": r.get("artistName") or "", "feedUrl": r.get("feedUrl") or "",
                                                     "cover": r.get("cover") or "", "genres": r.get("genres") or [], "count": r.get("trackCount") or 0,
                                                     "description": pods_text(r.get("descriptionPlain") or r.get("description"))[:600]}
                                                    for r in rows if r.get("feedUrl")]})
        if what == "feed":
            item_id = q("id")
            if not ABS_ID_RE.match(item_id):
                return self.send_json(404, {"error": "only Audiobookshelf's podcasts have feeds here"})
            try:
                _, eps = abs_feed_episodes(item_id)
            except (urllib.error.HTTPError, OSError, ValueError, LookupError) as e:
                return self.send_json(502, {"error": str(e) if isinstance(e, ValueError) else abs_error(e)})
            return self.send_json(200, {"episodes": eps})
        return self.send(404, b"not found")

    def podcasts_stream(self, path):
        """A book's or an episode's sound from Audiobookshelf, as it sends it (Range too: seeking)."""
        try:
            r = abs_open(path, headers={"Range": self.headers["Range"]} if self.headers.get("Range") else None, timeout=60)
        except LookupError:
            return self.send(409, b"Audiobookshelf isn't connected")
        except urllib.error.HTTPError as e:
            return self.send(e.code if e.code in (404, 416) else 502, b"")
        except OSError:
            return self.send(502, b"can't reach Audiobookshelf")
        with r:
            ctype = (r.headers.get("Content-Type") or "audio/mpeg").split(";")[0].strip().lower()
            if not ctype.startswith(("audio/", "video/")):
                ctype = "application/octet-stream"
            self.send_response(r.status)
            self.send_header("Content-Type", ctype)
            for name in ("Content-Length", "Content-Range", "Accept-Ranges"):
                if r.headers.get(name):
                    self.send_header(name, r.headers[name])
            self.send_header("Content-Disposition", "inline")
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "private, no-cache")
            self.end_headers()
            if self.command == "HEAD":
                return
            try:
                while chunk := r.read(256 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def iptv_get(self, what, query):
        q = lambda k: query.get(k, [""])[0]
        if what == "settings":
            return self.send_json(200, iptv_settings())
        if what == "channels":
            channels, errors = iptv_channels(again=q("again") == "1")
            return self.send_json(200, {"channels": [{**{k: c[k] for k in ("id", "name", "group")},
                                                      "logo": iptv_via(c["logo"], "i") if re.match(r"https?://", c["logo"]) else "",
                                                      "play": iptv_via(c["url"])} for c in channels], "errors": errors})
        if what == "via":
            url, kind = q("u"), q("k")
            if not re.match(r"https?://", url) or not hmac.compare_digest(q("s"), iptv_sign(url)):
                return self.send(403, b"")
            return self.iptv_relay(url, image=kind == "i")
        return self.send_json(404, {"error": "not found"})

    def iptv_post(self, what, body):
        if what == "playlists":
            lists = body.get("playlists")
            if not isinstance(lists, list) or len(lists) > 20:
                return self.send_json(400, {"error": "playlists: a list"})
            clean = []
            for x in lists:
                url = str((x or {}).get("url") or "").strip()
                if not (re.fullmatch(r"https?://[^\s\"'<>\\]{1,1000}", url) or re.fullmatch(r"/user/[^\x00\n]{1,1000}\.m3u8?", url, re.I)):
                    return self.send_json(400, {"error": f"{url[:80] or 'An empty one'}: an http(s):// address, or a .m3u file in your storage"})
                clean.append({"name": str(x.get("name") or "").strip()[:60], "url": url})
            iptv_save({**iptv_settings(), "playlists": clean})
            channels, errors = iptv_channels(again=True)
            return self.send_json(200, {"ok": True, "count": len(channels), "errors": errors})
        if what == "favorite":
            cid = str(body.get("id") or "")
            if not re.fullmatch(r"[0-9a-f]{16}", cid):
                return self.send_json(400, {"error": "no such channel"})
            st = iptv_settings()
            favs = [f for f in st["favorites"] if f != cid] + ([cid] if body.get("on") else [])
            iptv_save({**st, "favorites": favs[-500:]})
            return self.send_json(200, {"ok": True, "favorites": favs})
        return self.send_json(404, {"error": "not found"})

    def iptv_relay(self, url, image=False):
        """One of a channel's addresses: an HLS playlist (its addresses
        rewritten), a segment, a stream or a logo, as it comes."""
        try:
            r = iptv_fetch(url, timeout=20)
        except urllib.error.HTTPError as e:
            return self.send(e.code if e.code in (403, 404, 410) else 502, b"")
        except (OSError, ValueError):
            return self.send(502, b"the channel didn't answer")
        with r:
            ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            if image:
                if not ctype.startswith("image/") or ctype == "image/svg+xml":
                    return self.send(415, b"")
                data = r.read(2 * 1024 * 1024)
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "private, max-age=86400")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(data)
                return
            head = r.read(8)
            if head.startswith(b"#EXTM3U") or "mpegurl" in ctype:
                text = (head + r.read(4 * 1024 * 1024)).decode("utf-8", "replace")
                data = iptv_rewrite(text, r.geturl()).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/vnd.apple.mpegurl")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype if ctype.startswith(("video/", "audio/")) else "video/mp2t")
            if r.headers.get("Content-Length"):
                self.send_header("Content-Length", r.headers["Content-Length"])
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(head)
                while chunk := r.read(64 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                pass

    def contacts_get(self, what, query):
        q = lambda k: query.get(k, [""])[0]
        if what == "status":
            return self.send_json(200, contacts_status())
        if what in ("cards-status", "cards", "card", "card-photo"):
            try:
                if what == "cards-status":
                    return self.send_json(200, carddav_status())
                if what == "cards":
                    book, cards = carddav_state(force=q("again") == "1")
                    return self.send_json(200, {"book": book["name"], "contacts": sorted((card_public(c) for c in cards), key=lambda c: c["name"].casefold())})
                if not CARD_ID.fullmatch(q("id")):
                    return self.send_json(404, {"error": "no such contact"})
                if what == "card":
                    return self.send_json(200, card_detail(q("id")))
                c = card_by_id(q("id"))
                photo = next((p for p in vcard_props(c["text"]) if p["name"] == "PHOTO"), None) if c else None
                if not photo:
                    return self.send(404, b"no photo")
                value = photo["value"]
                if value.startswith("data:"):
                    kind, _, value = value[5:].partition(";base64,")
                else:
                    kind = "image/" + (photo["params"].get("TYPE", ["jpeg"])[0].lower() or "jpeg")
                data = base64.b64decode(re.sub(r"\s", "", value), validate=False)
                if not data[:4] in (b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"\xff\xd8\xff\xdb", b"\xff\xd8\xff\xee") and not data.startswith((b"\x89PNG", b"GIF8", b"\xff\xd8")):
                    return self.send(404, b"not a picture")
                return self.send(200, data, [("Content-Type", "image/png" if data.startswith(b"\x89PNG") else "image/gif" if data.startswith(b"GIF8") else "image/jpeg"),
                                             ("Cache-Control", "private, max-age=300")])
            except LookupError:
                return self.send_json(409, {"error": "No address book: set it up in Contacts."})
            except KeyError:
                return self.send_json(404, {"error": "no such contact"})
            except urllib.error.HTTPError as e:
                return self.send_json(502, {"error": f"The address book said {e.code}"})
            except (OSError, ValueError, ElementTree.ParseError) as e:
                return self.send_json(502, {"error": f"Can't reach the address book ({str(e)[:120]})"})
        try:
            if what == "list":
                page = int(q("page") or 1) if (q("page") or "1").isdigit() else 1
                return self.send_json(200, contacts_list(q("q").strip(), max(1, min(page, 10000))))
            if what == "contact" and CONTACT_ID.fullmatch(q("id")):
                return self.send_json(200, contact_detail(q("id")))
        except LookupError:
            return self.send_json(409, {"error": "Monica isn't connected", "status": contacts_status()})
        except (urllib.error.HTTPError, OSError, ValueError) as e:
            return self.send_json(404 if isinstance(e, urllib.error.HTTPError) and e.code == 404 else 502, {"error": monica_error(e)})
        return self.send_json(404, {"error": "not found"})

    def contacts_post(self, what, body):
        if what == "connect":
            token = str(body.get("token") or "").strip()
            if len(token) > 4000 or not re.fullmatch(r"[A-Za-z0-9._-]*", token):
                return self.send_json(400, {"error": "That doesn't look like a Monica token."})
            return self.send_json(200, contacts_connect(token))
        if what.startswith("card-"):
            try:
                return self.send_json(200, card_write(what, body))
            except KeyError:
                return self.send_json(404, {"error": "That contact isn't in the address book any more."})
            except LookupError as e:
                return self.send_json(409, {"error": str(e) if "Monica" in str(e) else "No address book."})
            except urllib.error.HTTPError as e:
                return self.send_json(409 if e.code == 412 else 502, {"error": "It changed on another device meanwhile: open it again." if e.code == 412 else f"The address book said {e.code}"})
            except ValueError as e:
                return self.send_json(400, {"error": str(e)})
            except OSError as e:
                return self.send_json(502, {"error": f"Can't reach the address book ({str(e)[:120]})"})
        try:
            return self.send_json(200, contacts_write(what, body))
        except LookupError:
            return self.send_json(409, {"error": "Monica isn't connected", "status": contacts_status()})
        except urllib.error.HTTPError as e:
            return self.send_json(502, {"error": monica_error(e)})
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        except OSError as e:
            return self.send_json(502, {"error": monica_error(e)})

    def videos_get(self, what, query):
        q = lambda k: query.get(k, [""])[0]
        if what == "status":
            return self.send_json(200, videos_status())
        if what == "local":
            return self.send_json(200, {"folders": videos_local()})
        if what == "stream":
            return self.videos_stream(q("id"))
        if what == "image":
            return self.videos_image(q("id"), q("w"), q("kind"))
        try:
            if what == "home":
                return self.send_json(200, jf_home())
            if what == "library":
                if not JF_ID_RE.match(q("id")):
                    return self.send_json(404, {"error": "no such library"})
                return self.send_json(200, jf_library(q("id"), max(0, int(q("start") or 0)), q("sort")))
            if what == "item":
                if not JF_ID_RE.match(q("id")):
                    return self.send_json(404, {"error": "no such video"})
                return self.send_json(200, jf_detail(q("id")))
            if what == "search":
                return self.send_json(200, jf_search(q("q")))
        except LookupError:
            return self.send_json(409, {"error": "Jellyfin isn't connected", "status": videos_status()})
        except urllib.error.HTTPError as e:
            return self.send_json(502 if e.code not in (404,) else 404, {"error": jf_error(e)})
        except (OSError, ValueError) as e:
            return self.send_json(502, {"error": jf_error(e)})
        return self.send_json(404, {"error": "not found"})

    def videos_post(self, what, body):
        if what == "connect":
            token = str(body.get("token") or "").strip()
            if len(token) > 200 or not re.fullmatch(r"[A-Za-z0-9_-]*", token):
                return self.send_json(400, {"error": "That doesn't look like a Jellyfin key."})
            return self.send_json(200, videos_connect(token))
        if what == "progress":
            try:
                got = videos_progress_set(str(body.get("id") or ""), body.get("pos"), body.get("dur"), bool(body.get("done")))
            except LookupError:
                return self.send_json(409, {"error": "Jellyfin isn't connected"})
            except (urllib.error.HTTPError, OSError, ValueError) as e:
                return self.send_json(502, {"error": jf_error(e)})
            return self.send_json(200 if got.get("ok") else 404, got)
        return self.send_json(404, {"error": "not found"})

    def videos_stream(self, item_id):
        """A film from Jellyfin as it is (no transcoding: the Pi can't), Range
        and all, so the player can seek."""
        if not JF_ID_RE.match(item_id or ""):
            return self.send(404, b"")
        try:
            r = jf_open(f"/Videos/{item_id}/stream", {"static": "true"}, headers={"Range": self.headers["Range"]} if self.headers.get("Range") else None, timeout=60)
        except LookupError:
            return self.send(409, b"Jellyfin isn't connected")
        except urllib.error.HTTPError as e:
            return self.send(e.code if e.code in (404, 416) else 502, b"")
        except OSError:
            return self.send(502, b"can't reach Jellyfin")
        with r:
            ctype = (r.headers.get("Content-Type") or "video/mp4").split(";")[0].strip().lower()
            if not ctype.startswith(("video/", "audio/")):
                ctype = "application/octet-stream"
            self.send_response(r.status)
            self.send_header("Content-Type", ctype)
            for name in ("Content-Length", "Content-Range", "Accept-Ranges"):
                if r.headers.get(name):
                    self.send_header(name, r.headers[name])
            self.send_header("Content-Disposition", "inline")
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "private, no-cache")
            self.end_headers()
            if self.command == "HEAD":
                return
            try:
                while chunk := r.read(256 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def videos_image(self, item_id, width, kind=""):
        """A poster or a still, kept here a week (Jellyfin's are the same until it
        rescans). kind=backdrop: the wide picture behind it (TV mode's top
        shelf), else its poster."""
        if not JF_ID_RE.match(item_id or ""):
            return self.send(404, b"")
        w = {"600": 600, "1200": 1200, "1920": 1920}.get(width, 300)
        back = kind == "backdrop"
        cached = VIDEOS_CACHE / f"{item_id}-{'b' if back else ''}{w}.jpg"
        try:
            if cached.is_file() and time.time() - cached.stat().st_mtime < 7 * 86400:
                return self.send(200, cached.read_bytes(), "image/jpeg", [("Cache-Control", "private, max-age=86400")])
            data = None
            for image in (["Backdrop", "Primary"] if back else ["Primary"]):
                try:
                    with jf_open(f"/Items/{item_id}/Images/{image}", {"maxWidth": w, "quality": 85, "format": "Jpg"}, timeout=30) as r:
                        data = r.read(8 * 1024 * 1024)
                    break
                except urllib.error.HTTPError as e:
                    if e.code != 404 or image == "Primary":
                        raise
        except (LookupError, urllib.error.HTTPError, OSError):
            return self.send(404, b"")
        VIDEOS_CACHE.mkdir(parents=True, exist_ok=True)
        try:
            cached.write_bytes(data)
        except OSError:
            pass
        return self.send(200, data, "image/jpeg", [("Cache-Control", "private, max-age=86400")])

    def podcasts_post(self, what, body):
        item_id = str(body.get("id") or "")
        ep = str(body.get("ep") or "")
        on_abs = bool(ABS_ID_RE.match(item_id))
        if on_abs and ep and not ABS_EP_RE.match(ep):
            return self.send_json(400, {"error": "ep: not an episode"})
        num = lambda k: float(body.get(k) or 0) if isinstance(body.get(k), (int, float)) else 0.0
        try:
            if what == "connect":
                token = str(body.get("token") or "").strip()
                if len(token) > 4096 or re.search(r"\s", token):
                    return self.send_json(400, {"error": "That doesn't look like a key"})
                return self.send_json(200, pods_connect(token))
            if what == "play":
                return self.send_json(200, abs_play(item_id, ep) if on_abs else pods_local_play(item_id, ep))
            if what in ("sync", "close"):
                t, d = max(0.0, num("t")), max(0.0, num("d"))
                if on_abs:
                    abs_sync(item_id, ep, str(body.get("session") or ""), t, d, num("listened"), close=what == "close")
                elif item_id in pods_local()[1] and (not ep or pods_local_file(item_id, ep)):
                    pods_progress_set(f"{item_id}|{ep}", t=round(t, 1), d=round(d, 1), done=bool(d and t >= d - 2), hide=False)
                else:
                    return self.send_json(404, {"error": "no such book"})
                return self.send_json(200, {"ok": True})
            if what == "played":
                done = bool(body.get("done"))
                if on_abs:
                    change = {"isFinished": True} if done else {"isFinished": False, "currentTime": 0, "progress": 0}
                    abs_json(f"me/progress/{item_id}" + (f"/{ep}" if ep else ""), body=change, method="PATCH")
                elif item_id in pods_local()[1]:
                    pods_progress_set(f"{item_id}|{ep}", done=done, hide=False, **({} if done else {"t": 0}))
                else:
                    return self.send_json(404, {"error": "no such book"})
                return self.send_json(200, {"ok": True})
            if what == "hide":
                # Out of Continue: Audiobookshelf by its progress's id.
                if on_abs:
                    pid = str(body.get("pid") or "")
                    if not re.fullmatch(r"[0-9a-f-]{36}", pid):
                        return self.send_json(400, {"error": "pid: not an id"})
                    abs_json(f"me/progress/{pid}/remove-from-continue-listening")
                elif item_id in pods_local()[1]:
                    pods_progress_set(f"{item_id}|{ep}", hide=True)
                return self.send_json(200, {"ok": True})
            if what == "subscribe":
                url = str(body.get("feedUrl") or "").strip()
                if not re.fullmatch(r"https?://[^\s\"'<>]{4,2000}", url):
                    return self.send_json(400, {"error": "feedUrl: a feed's address"})
                lib = str(body.get("library") or "") or None
                if lib and not ABS_ID_RE.match(lib):
                    return self.send_json(400, {"error": "library: not an id"})
                return self.send_json(200, abs_subscribe(url, lib))
            if what == "checknew":
                if not on_abs:
                    return self.send_json(400, {"error": "Only Audiobookshelf looks for new episodes"})
                got = abs_json(f"podcasts/{item_id}/checknew", {"limit": 5}, timeout=90)
                return self.send_json(200, {"found": len(got.get("episodes") or [])})
            if what == "download":
                urls = body.get("urls")
                if not on_abs or not isinstance(urls, list) or not 0 < len(urls) <= 100 or not all(isinstance(u, str) and len(u) < 2100 for u in urls):
                    return self.send_json(400, {"error": "urls: the episodes' addresses"})
                return self.send_json(200, {"queued": abs_download(item_id, urls)})
        except LookupError as e:
            return self.send_json(404, {"error": str(e).strip("'") if not on_abs else abs_error(e)})
        except urllib.error.HTTPError as e:
            return self.send_json(502, {"error": abs_error(e)})
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        except OSError as e:
            return self.send_json(502, {"error": abs_error(e)})
        return self.send(404, b"not found")

    def gallery_change(self, body):
        """A photo's menu (or several): favorite or not, archive or not, to the
        Trash, into an album, into a new one. Each through Immich's own API,
        with ids checked; Immich's Trash keeps them 30 days."""
        ids = body.get("ids")
        action = body.get("action")
        if not isinstance(ids, list) or not 0 < len(ids) <= 200 or not all(isinstance(i, str) and UUID_RE.match(i) for i in ids):
            return self.send_json(400, {"error": "ids: up to 200 Immich ids"})
        need = {"favorite": "asset.update", "archive": "asset.update", "trash": "asset.delete",
                "album-add": "albumAsset.create", "album-new": "album.create"}.get(action)
        if not need:
            return self.send_json(400, {"error": "action: favorite, archive, trash, album-add or album-new"})
        try:
            if action in ("favorite", "archive"):
                on = body.get("on")
                if not isinstance(on, bool):
                    return self.send_json(400, {"error": "on: true or false"})
                change = {"isFavorite": on} if action == "favorite" else {"visibility": "archive" if on else "timeline"}
                with immich_open("assets", body={"ids": ids, **change}, method="PUT"):
                    pass
            elif action == "trash":
                with immich_open("assets", body={"ids": ids, "force": False}, method="DELETE"):
                    pass
            elif action == "album-add":
                album = body.get("albumId")
                if not isinstance(album, str) or not UUID_RE.match(album):
                    return self.send_json(400, {"error": "albumId: an album's id"})
                got = immich_json(f"albums/{album}/assets", body={"ids": ids}, method="PUT")
                added = sum(1 for r in got if r.get("success")) if isinstance(got, list) else len(ids)
                return self.send_json(200, {"ok": True, "added": added})
            else:
                name = body.get("albumName")
                if not isinstance(name, str) or not name.strip() or len(name) > 200:
                    return self.send_json(400, {"error": "albumName: up to 200 characters"})
                got = immich_json("albums", body={"albumName": name.strip(), "assetIds": ids}, method="POST")
                return self.send_json(200, {"ok": True, "album": {"id": got.get("id"), "albumName": got.get("albumName")}})
        except LookupError:
            return self.send_json(409, {"error": "Gallery isn't connected to Immich"})
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                return self.send_json(403, {"error": f"Gallery's Immich key may not do that: it needs {need}", "need": need})
            return self.send_json(502, {"error": f"Immich said {e.code}"})
        except (OSError, ValueError) as e:
            return self.send_json(502, {"error": f"can't reach Immich ({e})"})
        return self.send_json(200, {"ok": True})

    def gallery_get(self, what, query):
        try:
            if what == "status":
                return self.send_json(200, gallery_status())
            filters = ("albumId", "personId", "isFavorite", "order", "visibility")
            if what == "buckets":
                return self.send_json(200, immich_json("timeline/buckets", gallery_query(query, filters)))
            if what == "bucket":
                q = gallery_query(query, (*filters, "timeBucket"))
                if "timeBucket" not in q:
                    raise ValueError("timeBucket: a date")
                return self.send_json(200, immich_json("timeline/bucket", q))
            if what == "albums":
                return self.send_json(200, immich_json("albums"))
            if what == "people":
                people = []
                for page in range(1, 21):
                    got = immich_json("people", {"withHidden": "false", "page": page, "size": 500})
                    people += got.get("people") or []
                    if not got.get("hasNextPage"):
                        break
                return self.send_json(200, {"people": people})
            if what == "memories":
                # Today's (On this day), not every one there's been. A date:
                # Immich 3 refuses a time with it (400), older ones read either.
                try:
                    return self.send_json(200, immich_json("memories", {"for": time.strftime("%Y-%m-%d")}))
                except urllib.error.HTTPError as e:
                    if e.code == 403:
                        return self.send_json(200, [])  # the key may not read them: none
                    raise
            if what == "local":
                return self.gallery_local_reply()
            if what == "local-thumb":
                return self.gallery_local_thumb(query.get("path", [""])[0])
            if what == "markers":
                return self.send_json(200, [{k: m.get(k) for k in ("id", "lat", "lon", "city", "state", "country")}
                                            for m in immich_json("map/markers")])
            if what == "cities":
                return self.send_json(200, [{"id": a["id"], "city": (a.get("exifInfo") or {}).get("city"), "state": (a.get("exifInfo") or {}).get("state"),
                                             "country": (a.get("exifInfo") or {}).get("country")} for a in immich_json("search/cities")])
            kind, _, aid = what.partition("/")
            if not UUID_RE.match(aid):
                return self.send_json(404, {"error": "not found"})
            if kind == "faces":
                return self.send_json(200, [{"box": [f.get("boundingBoxX1"), f.get("boundingBoxY1"), f.get("boundingBoxX2"), f.get("boundingBoxY2")],
                                             "size": [f.get("imageWidth"), f.get("imageHeight")],
                                             "person": {k: (f.get("person") or {}).get(k) for k in ("id", "name")} if f.get("person") else None}
                                            for f in immich_json("faces", {"id": aid})])
            if kind == "album-zip-info":
                info = immich_json("download/info", body={"albumId": aid}, method="POST")
                return self.send_json(200, {"totalSize": info.get("totalSize"), "parts": [a.get("size") for a in info.get("archives") or []]})
            if kind == "album-zip":
                return self.gallery_album_zip(aid, query)
            if kind == "asset":
                return self.send_json(200, immich_json(f"assets/{aid}"))
            if kind == "albums-of":
                return self.send_json(200, immich_json("albums", {"assetId": aid}))
            if kind == "album":
                return self.send_json(200, immich_json(f"albums/{aid}", {"withoutAssets": "true"}))
            if kind == "person":
                return self.send_json(200, immich_json(f"people/{aid}"))
            if kind == "thumb":
                size = gallery_query(query, ("size",)).get("size", "thumbnail")
                return self.gallery_stream(f"assets/{aid}/thumbnail", {"size": size}, ("image/",), cache=86400)
            if kind == "face":
                return self.gallery_stream(f"people/{aid}/thumbnail", None, ("image/",), cache=86400)
            if kind == "video":
                return self.gallery_stream(f"assets/{aid}/video/playback", None, ("video/",))
            if kind == "original":
                return self.gallery_stream(f"assets/{aid}/original", None, None, download=True)
            return self.send_json(404, {"error": "not found"})
        except LookupError:
            return self.send_json(409, {"error": "Gallery isn't set up", "status": gallery_status()})
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        except urllib.error.HTTPError as e:
            return self.send_json(e.code if e.code in (400, 401, 403, 404) else 502, {"error": f"Immich said {e.code}", "immich": e.code})
        except OSError as e:
            return self.send_json(502, {"error": f"can't reach Immich ({e})"})

    # Documents: what it asks Paperless, passed on (the token stays here).
    def documents_get(self, what, query):
        try:
            if what == "status":
                return self.send_json(200, documents_status())
            if what == "local":
                return self.send_json(200, documents_local())
            if what == "list":
                return self.send_json(200, paperless_json("documents/", documents_query(query)))
            if what == "meta":
                return self.send_json(200, {
                    "tags": [{k: t.get(k) for k in ("id", "name", "color", "text_color", "is_inbox_tag", "document_count", "parent")} for t in paperless_all("tags/")],
                    "correspondents": [{k: c.get(k) for k in ("id", "name", "document_count", "last_correspondence")} for c in paperless_all("correspondents/")],
                    "types": [{k: t.get(k) for k in ("id", "name", "document_count")} for t in paperless_all("document_types/")],
                })
            kind, _, did = what.partition("/")
            if not did.isdigit() or not 0 < int(did) < 10 ** 9:
                return self.send_json(404, {"error": "not found"})
            if kind == "doc":
                return self.send_json(200, paperless_json(f"documents/{did}/"))
            if kind == "metadata":
                return self.send_json(200, paperless_json(f"documents/{did}/metadata/"))
            if kind == "thumb":
                return self.paperless_stream(f"documents/{did}/thumb/", None, ("image/",), cache=3600)
            if kind == "preview":
                return self.paperless_stream(f"documents/{did}/preview/", None, ("application/pdf", "image/"), inline_pdf=True)
            if kind == "download":
                return self.paperless_stream(f"documents/{did}/download/", {"original": "true"}, None, download=True)
            return self.send_json(404, {"error": "not found"})
        except LookupError:
            return self.send_json(409, {"error": "Documents isn't set up", "status": documents_status()})
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        except urllib.error.HTTPError as e:
            return self.send_json(e.code if e.code in (400, 401, 403, 404) else 502, {"error": f"Paperless said {e.code}", "paperless": e.code})
        except OSError as e:
            return self.send_json(502, {"error": f"can't reach Paperless ({e})"})

    def tasks_get(self, what, query):
        try:
            if what == "status":
                return self.send_json(200, tasks_status())
            return self.send_json(200, tasks_read(what, query))
        except KeyError as e:
            return self.send_json(404, {"error": str(e).strip("'")})
        except LookupError:
            return self.send_json(409, {"error": "Tasks isn't connected to Vikunja"})
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        except urllib.error.HTTPError as e:
            return self.send_json(502, {"error": f"Vikunja said {e.code}", "vikunja": e.code})
        except OSError as e:
            return self.send_json(502, {"error": f"can't reach Vikunja ({e})"})

    def tasks_post(self, body):
        if not isinstance(body, dict):
            return self.send_json(400, {"error": "a JSON object"})
        try:
            return self.send_json(200, tasks_write(body))
        except KeyError as e:
            return self.send_json(404, {"error": str(e).strip("'")})
        except LookupError:
            return self.send_json(409, {"error": "Tasks isn't connected to Vikunja"})
        except (ValueError, TypeError) as e:
            return self.send_json(400, {"error": str(e)})
        except urllib.error.HTTPError as e:
            try:
                said = json.loads(e.read()).get("message")
            except (ValueError, AttributeError, OSError):
                said = None
            return self.send_json(502, {"error": f"Vikunja said {e.code}{f': {said}' if said else ''}", "vikunja": e.code})
        except OSError as e:
            return self.send_json(502, {"error": f"can't reach Vikunja ({e})"})

    def calendar_post(self, body):
        if not isinstance(body, dict):
            return self.send_json(400, {"error": "a JSON object"})
        viewer = ical.named_zone(str(body.get("tz") or "")[:64]) or datetime.timezone.utc
        try:
            return self.send_json(200, calendar_write(body, viewer))
        except LookupError as e:
            return self.send_json(409, {"error": "Calendar isn't set up" if str(e) == "not set up" else str(e)})
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        except urllib.error.HTTPError as e:
            if e.code == 412:
                return self.send_json(409, {"error": "It changed somewhere else meanwhile: it's shown as it is now; make your change again.", "conflict": True})
            if e.code in (401, 403):
                return self.send_json(403, {"error": "The calendar server didn't let it be changed (a calendar you may only read?)."})
            return self.send_json(502, {"error": f"the calendar server said {e.code}"})
        except (OSError, ElementTree.ParseError) as e:
            return self.send_json(502, {"error": f"can't reach the calendar server ({e})"})

    def calendar_get(self, what, query):
        try:
            if what == "status":
                return self.send_json(200, calendar_status())
            if what == "events":
                return self.send_json(200, calendar_events(query))
            return self.send_json(404, {"error": "not found"})
        except LookupError:
            return self.send_json(409, {"error": "Calendar isn't set up", "status": calendar_status()})
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        except urllib.error.HTTPError as e:
            return self.send_json(502, {"error": f"the calendar server said {e.code}", "caldav": e.code})
        except (OSError, ElementTree.ParseError) as e:
            return self.send_json(502, {"error": f"can't reach the calendar server ({e})"})

    def paperless_stream(self, path, query, kinds, cache=0, download=False, inline_pdf=False):
        """A thumbnail, a preview or an original from Paperless, as it sends it."""
        try:
            r = paperless_open(path, query, timeout=60)
        except urllib.error.HTTPError as e:
            return self.send(e.code if e.code == 404 else 502, b"")
        with r:
            ctype = (r.headers.get("Content-Type") or "application/octet-stream").split(";")[0].strip().lower()
            if kinds and not ctype.startswith(kinds):
                return self.send(502, b"not a picture or a PDF")
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream" if download else ctype)
            if r.headers.get("Content-Length"):
                self.send_header("Content-Length", r.headers["Content-Length"])
            given = r.headers.get("Content-Disposition") or ""
            self.send_header("Content-Disposition", ("attachment" + given[given.index(";"):] if ";" in given else "attachment") if download else "inline")
            # A PDF keeps the browser's own viewer; anything else can't run a thing.
            self.send_header("Content-Security-Policy", "default-src 'none'" if inline_pdf and ctype == "application/pdf" else "default-src 'none'; sandbox")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", f"private, max-age={cache}" if cache else "private, no-cache")
            self.end_headers()
            if self.command == "HEAD":
                return
            try:
                while chunk := r.read(256 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def documents_upload(self, query):
        """A file for Paperless to read (PUT, the file as the body): its task's id."""
        name = query.get("name", [""])[0]
        try:
            length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            length = -1
        if not good_name(name) or len(name) > 200:
            return self.send_json(400, {"error": "a file name"})
        if not 0 < length <= UPLOAD_PAPERLESS_LIMIT:
            return self.send_json(413, {"error": "too big (200 MB at most)"})
        data = self.rfile.read(length)
        if len(data) != length:
            return self.send_json(400, {"error": "the upload stopped part-way"})
        return self.send_json(*paperless_post_file(name, data))

    def documents_post(self, what, body):
        """upload-path {path}: a file already in adlerOS, for Paperless to read.
        save {id, to}: a document's original, into a folder of yours (to: the
        file's path there; its name taken already, 'name (2)')."""
        if what == "upload-path":
            place, real = locate(body.get("path"))
            if not real or not real.is_file():
                return self.send_json(404, {"error": "no such file"})
            if real.stat().st_size > UPLOAD_PAPERLESS_LIMIT:
                return self.send_json(413, {"error": "too big (200 MB at most)"})
            return self.send_json(*paperless_post_file(real.name, real.read_bytes()))
        if what == "save":
            doc, to = body.get("id"), body.get("to")
            if not isinstance(doc, int) or doc < 1 or not isinstance(to, str) or "/" not in to.strip("/"):
                return self.send_json(400, {"error": "expected {id, to}"})
            folder, name = to.rstrip("/").rsplit("/", 1)
            place, real = locate(folder)
            if not real or not real.is_dir() or not good_name(name):
                return self.send_json(400, {"error": "a folder and a file name"})
            if place not in WRITABLE:
                return self.send_json(403, {"error": "pick a folder in Desktop or User"})
            dest = unique_name(real, name)
            part = dest.with_name(f".{dest.name}.partial")
            try:
                with paperless_open(f"documents/{doc}/download/", {"original": "true"}, timeout=120) as r, open(part, "wb") as out:
                    shutil.copyfileobj(r, out, 256 * 1024)
                os.replace(part, dest)
            except LookupError:
                return self.send_json(409, {"error": "Documents isn't set up"})
            except urllib.error.HTTPError as e:
                part.unlink(missing_ok=True)
                return self.send_json(404 if e.code == 404 else 502, {"error": f"Paperless said {e.code}"})
            except OSError as e:
                part.unlink(missing_ok=True)
                return self.send_json(502, {"error": f"couldn't save it ({e})"})
            _search_wake.set()
            return self.send_json(200, {"ok": True, "path": place_path(place, dest)})
        return self.send_json(404, {"error": "unknown"})

    def gallery_local_reply(self):
        body = json.dumps(gallery_local(), separators=(",", ":")).encode()
        headers = [("Cache-Control", "no-store"), ("Vary", "Accept-Encoding")]
        if "gzip" in self.headers.get("Accept-Encoding", ""):
            body = gzip.compress(body, 6)
            headers.append(("Content-Encoding", "gzip"))
        return self.send(200, body, "application/json", headers)

    def gallery_local_thumb(self, path):
        """A photo small: its EXIF thumbnail, else (a picture a browser draws) itself."""
        virtual, top = media_root("GALLERY_DIR", "Gallery")
        place, real = locate(path)
        if not top or not real or not real.is_file() or not real.is_relative_to(top.resolve()) or real.suffix.lower() not in GALLERY_SHOWN:
            return self.send(404, b"no picture")
        thumb = exif_thumbnail(real) if real.suffix.lower() in (".jpg", ".jpeg") else None
        if thumb:
            return self.send(200, thumb, "image/jpeg", [("Cache-Control", "private, max-age=86400")], csp="default-src 'none'; sandbox")
        return self.send_file_stream(real, inline=True)

    def gallery_search(self, body):
        # {query, page}: Immich's smart search; {city, country, page}: a place's photos, newest first.
        query, city = body.get("query"), body.get("city")
        page = body.get("page") or 1
        if not isinstance(page, int) or not 0 < page < 1000 or not any(isinstance(x, str) and x.strip() and len(x) <= 500 for x in (query, city)) \
                or not all(x is None or isinstance(x, str) and len(x) <= 500 for x in (query, city, body.get("country"))):
            return self.send_json(400, {"error": "expected {query, page} or {city, country, page}"})
        try:
            if city:
                found = immich_json("search/metadata", body={"city": city, **({"country": body["country"]} if body.get("country") else {}),
                                                             "page": page, "size": 100, "withExif": True, "order": "desc"}, method="POST")
            else:
                found = immich_json("search/smart", body={"query": query.strip(), "page": page, "size": 100, "withExif": True}, method="POST")
        except LookupError:
            return self.send_json(409, {"error": "Gallery isn't set up"})
        except urllib.error.HTTPError as e:
            return self.send_json(e.code if e.code in (400, 401, 403) else 502, {"error": f"Immich said {e.code}", "immich": e.code})
        except OSError as e:
            return self.send_json(502, {"error": f"can't reach Immich ({e})"})
        assets = found.get("assets") or {}
        return self.send_json(200, {"items": [gallery_asset_lite(a) for a in assets.get("items") or []], "nextPage": assets.get("nextPage")})

    def gallery_album_zip(self, aid, query):
        """An album's photos as a zip (a part of it, when Immich splits a big one)."""
        part = query.get("part", ["0"])[0]
        if not part.isdigit():
            return self.send_json(400, {"error": "part: a number"})
        info = immich_json("download/info", body={"albumId": aid}, method="POST")
        archives = info.get("archives") or []
        if int(part) >= len(archives):
            return self.send_json(404, {"error": "no such part"})
        name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", immich_json(f"albums/{aid}", {"withoutAssets": "true"}).get("albumName") or "Album")[:120]
        filename = f"{name}{f' ({int(part) + 1} of {len(archives)})' if len(archives) > 1 else ''}.zip"
        r = immich_open("download/archive", body={"assetIds": archives[int(part)]["assetIds"]}, method="POST", timeout=120)
        with r:
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            if r.headers.get("Content-Length"):
                self.send_header("Content-Length", r.headers["Content-Length"])
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{urllib.parse.quote(filename)}")
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "private, no-store")
            self.end_headers()
            try:
                while chunk := r.read(256 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def gallery_stream(self, path, query, kinds, cache=0, download=False):
        """A picture or a video from Immich, as it sends it (Range too: seeking)."""
        try:
            r = immich_open(path, query, headers={"Range": self.headers["Range"]} if self.headers.get("Range") else None, timeout=60)
        except LookupError:
            return self.send(409, b"Gallery isn't set up")
        except urllib.error.HTTPError as e:
            return self.send(e.code if e.code in (404, 416) else 502, b"")
        except OSError:
            return self.send(502, b"can't reach Immich")
        with r:
            ctype = (r.headers.get("Content-Type") or "application/octet-stream").split(";")[0].strip().lower()
            if kinds and not ctype.startswith(kinds):
                return self.send(502, b"not a picture or a video")
            self.send_response(r.status)
            self.send_header("Content-Type", "application/octet-stream" if download else ctype)
            for name in ("Content-Length", "Content-Range", "Accept-Ranges"):
                if r.headers.get(name):
                    self.send_header(name, r.headers[name])
            given = r.headers.get("Content-Disposition") or ""
            self.send_header("Content-Disposition", ("attachment" + given[given.index(";"):] if ";" in given else "attachment") if download else "inline")
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", f"private, max-age={cache}" if cache else "private, no-cache")
            self.end_headers()
            if self.command == "HEAD":
                return
            try:
                while chunk := r.read(256 * 1024):
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass  # the page stopped it (a video sought elsewhere)

    def music_list_file(self, pid, virtual):
        """(real file, place) for a playlist's id, if it may change."""
        if not isinstance(pid, str) or not pid:
            return None, None
        place, real = locate(pid if pid.startswith("/") else f"{virtual}/{pid}")
        if not real or not real.is_file() or real.suffix.lower() not in PLAYLIST_SUFFIXES or place not in WRITABLE:
            return None, None
        return real, place

    def files_post(self, what, body):
        if not places_on():
            return self.send_json(404, {"error": "no storage folder is mounted"})

        def in_trash(place, real):
            return place in WRITABLE and real.is_relative_to(PLACES[place].resolve() / TRASH)

        if what == "share":
            # A share link (the page made its token). Anything you can download
            # can be shared: nothing in the file changes.
            place, real = locate(body.get("path"))
            token, days = body.get("token"), body.get("days")
            if (not real or not real.is_file() or not isinstance(token, str) or not SHARE_TOKEN.fullmatch(token)
                    or type(days) is not int or days not in SHARE_DAYS):
                return self.send_json(400, {"error": "expected a file, a token and days (1, 7 or 30)"})
            with _shares_lock:
                links = shares()
                if token in links:
                    return self.send_json(409, {"error": "that link exists already"})
                if len(links) >= SHARE_MAX:
                    return self.send_json(409, {"error": f"{SHARE_MAX} links are running already; stop some first"})
                until = time.time() + days * 86400
                links[token] = {"path": place_path(place, real), "until": until}
                write_private(SHARES, json.dumps(links, separators=(",", ":")))
            return self.send_json(200, {"ok": True, "until": until})
        if what == "unshare":
            # Every link to that file stops working.
            place, real = locate(body.get("path"), must_exist=False)
            if not real:
                return self.send_json(400, {"error": "expected a file's path"})
            where = place_path(place, real)
            with _shares_lock:
                links = shares()
                kept = {t: link for t, link in links.items() if link["path"] != where}
                write_private(SHARES, json.dumps(kept, separators=(",", ":")))
            return self.send_json(200, {"ok": True, "stopped": len(links) - len(kept)})
        if what == "text":
            # Save from the editor; with "mtime", only if nobody changed it since.
            place, real = locate(body.get("path"), must_exist=False)
            text = body.get("text")
            if not real or is_top(place, real) or in_trash(place, real) or not isinstance(text, str):
                return self.send_json(400, {"error": "expected path and text"})
            data = text.encode("utf-8")
            if len(data) > TEXT_LIMIT:
                return self.send_json(413, {"error": "too big (over 2 MB)"})
            if place == "root":
                return self.root_change("text", path=place_path(place, real), text=text, mtime=body.get("mtime"))
            if real.exists():
                if not real.is_file():
                    return self.send_json(409, {"error": "that's a folder"})
                if isinstance(body.get("mtime"), (int, float)) and abs(real.stat().st_mtime - body["mtime"]) > 0.001:
                    return self.send_json(409, {"error": "changed since you opened it", "conflict": True})
            elif body.get("mtime") is not None or not real.parent.is_dir():
                return self.send_json(404, {"error": "it's gone, or its folder is"})
            if body.get("create") is True and real.exists():
                return self.send_json(409, {"error": "there's one by that name already", "exists": True})
            tmp = real.with_name(f".{real.name}.{secrets.token_hex(4)}.saving")
            tmp.write_bytes(data)
            if real.exists():
                os.chmod(tmp, real.stat().st_mode & 0o7777)
            os.replace(tmp, real)
            return self.send_json(200, {"ok": True, "mtime": real.stat().st_mtime, "path": place_path(place, real)})
        if what == "mkdir":
            place, parent = locate(body.get("path", ""))
            if not parent or not parent.is_dir() or in_trash(place, parent) or not good_name(body.get("name")):
                return self.send_json(400, {"error": "a folder name, without /"})
            if place == "root":
                return self.root_change("mkdir", path=place_path(place, parent), name=body["name"])
            target = parent / body["name"]
            if target.exists():
                return self.send_json(409, {"error": "there's already something called that"})
            target.mkdir()
            return self.send_json(200, {"ok": True, "path": place_path(place, target)})
        if what == "rename":
            place, real = locate(body.get("path"))
            if not real or is_kept(place, real) or in_trash(place, real) or not good_name(body.get("name")):
                return self.send_json(400, {"error": "a new name, without /"})
            if place == "root":
                return self.root_change("rename", path=place_path(place, real), name=body["name"])
            target = real.parent / body["name"]
            if target.exists():
                return self.send_json(409, {"error": "there's already something called that"})
            real.rename(target)
            return self.send_json(200, {"ok": True, "path": place_path(place, target)})
        if what == "delete":
            # Into the Trash, not gone: restore from the Trash view.
            paths = body.get("paths")
            if not isinstance(paths, list) or not 0 < len(paths) <= 500:
                return self.send_json(400, {"error": "expected paths"})
            found = [locate(p) for p in paths]
            if any(not real or is_kept(place, real) or in_trash(place, real) for place, real in found):
                return self.send_json(400, {"error": "can't delete that (a place itself, a folder at Root's top, or something already in the Trash)"})
            in_root = [place_path(place, real) for place, real in found if place == "root"]
            if in_root and self.root_refused():
                return None
            moved = 0
            for place, real in found:
                if place in WRITABLE:
                    to_trash(place, real)
                    moved += 1
            if in_root:
                return self.root_change("delete", paths=in_root)
            return self.send_json(200, {"ok": True, "moved": moved})
        if what in ("move", "copy"):
            paths, to = body.get("paths"), body.get("to")
            if not isinstance(paths, list) or not 0 < len(paths) <= 500:
                return self.send_json(400, {"error": "expected paths"})
            dest, folder = locate(to)
            if not folder or not folder.is_dir() or in_trash(dest, folder):
                return self.send_json(400, {"error": "pick a folder to put them in"})
            sources = [locate(p) for p in paths]
            for place, src in sources:
                if not src or in_trash(place, src) or (what == "move" and is_kept(place, src)):
                    return self.send_json(400, {"error": f"can't {what} that"})
                if folder == src or folder.is_relative_to(src):
                    return self.send_json(400, {"error": "a folder can't go inside itself"})
            if what == "move" and all(src.parent == folder for _, src in sources):
                return self.send_json(200, {"ok": True, "task": None})  # already there
            if dest == "root" or (what == "move" and any(place == "root" for place, _ in sources)):
                return self.root_change(what, paths=[place_path(p, s) for p, s in sources], to=place_path(dest, folder))
            task = transfer(sources, folder, copy=what == "copy")
            return self.send_json(200, {"ok": True, "task": task})
        if what in ("restore", "empty-trash"):
            ids = body.get("ids") if what == "restore" else [i["id"] for i in trash_items()]
            if not isinstance(ids, list):
                return self.send_json(400, {"error": "expected ids"})
            done, to_root = 0, []
            for item_id in ids:
                place, slot = trash_slot(item_id)
                if not slot:
                    continue
                if what == "empty-trash":
                    shutil.rmtree(slot)
                    done += 1
                    continue
                item = next((p for p in slot.iterdir() if p.name != "meta.json"), None)
                try:
                    origin = json.loads((slot / "meta.json").read_text()).get("from", "")
                except (OSError, ValueError):
                    origin = ""
                if not any(origin == f"/{p}" or origin.startswith(f"/{p}/") for p in PLACES):
                    origin = "/user" + (origin or "/" + (item.name if item else ""))
                if origin.startswith("/root/"):
                    to_root.append(item_id)
                    continue
                back, parent = locate(str(Path(origin).parent))
                if not parent or not parent.is_dir() or back not in WRITABLE:
                    parent = PLACES[place].resolve()  # its folder is gone: the top of its place
                if item:
                    shutil.move(str(item), str(unique_name(parent, item.name)))
                shutil.rmtree(slot)
                done += 1
            if to_root:
                return self.root_change("restore", ids=to_root)
            return self.send_json(200, {"ok": True, "done": done})
        return self.send(404, b"not found")

    def do_PUT(self):
        """Upload: PUT /api/files/upload?dir=/user/Documents&name=a.pdf, the
        file as the body. A cross-site page can't send a PUT with your cookie."""
        url = urllib.parse.urlsplit(self.path)
        query = urllib.parse.parse_qs(url.query)
        if url.path not in ("/api/files/upload", "/api/paperless/upload"):
            return self.send(404, b"not found")
        if self.cross_site():
            return self.send_json(403, {"error": "only adlerOS's own page can do that"})
        if not self.logged_in():
            return self.send_json(401, {"error": "login required"})
        if url.path == "/api/paperless/upload":
            return self.documents_upload(query)
        if not places_on():
            return self.send_json(404, {"error": "no storage folder is mounted"})
        _search_wake.set()  # a new file to find
        place, folder = locate(query.get("dir", [""])[0])
        name = query.get("name", [""])[0]
        try:
            length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            length = -1
        if place == "root":
            return self.send_json(400, {"error": "Root takes no uploads: upload to the Desktop or User, then move it"})
        if not folder or not folder.is_dir() or not good_name(name) or folder.is_relative_to(PLACES[place].resolve() / TRASH):
            return self.send_json(400, {"error": "a folder and a file name"})
        if not 0 <= length <= UPLOAD_LIMIT:
            return self.send_json(413, {"error": "too big"})
        target = folder / name
        if target.exists() and query.get("replace", ["0"])[0] != "1":
            target = unique_name(folder, name)
        part = folder / f".{name}.{secrets.token_hex(4)}.part"
        try:
            with open(part, "wb") as f:
                left = length
                while left > 0:
                    chunk = self.rfile.read(min(1024 * 1024, left))
                    if not chunk:
                        raise OSError("the upload stopped part-way")
                    f.write(chunk)
                    left -= len(chunk)
            os.replace(part, target)
        except OSError as e:
            part.unlink(missing_ok=True)
            return self.send_json(500, {"error": str(e)})
        return self.send_json(200, {"ok": True, "path": place_path(place, target), "name": target.name})

    def open_terminal(self, body):
        """A new shell: admin mode (your password turned it on) and the
        terminal switched on, on the machine."""
        if not self.admin():
            return self.send_json(403, {"error": "admin mode is off", "admin": True})
        if not terminal_enabled():
            return self.send_json(409, {"error": "the terminal is off: set ADLEROS_TERMINAL=on and re-run install.sh"})
        try:
            rows, cols = int(body.get("rows", 24)), int(body.get("cols", 80))
        except (TypeError, ValueError):
            return self.send_json(400, {"error": "rows and cols: numbers"})
        # Open in Terminal: a folder of My Computer's, as it is on the machine.
        where = ""
        if body.get("path"):
            place, real = locate(body.get("path"))
            host = place_host(place) if place else ""
            if not real or not real.is_dir() or not host:
                return self.send_json(400, {"error": "that folder can't be opened in a terminal"})
            rel = real.relative_to(PLACES[place].resolve())
            where = os.path.normpath(os.path.join(host, str(rel)))
        sid = secrets.token_hex(16)
        TERM_DIR.mkdir(parents=True, exist_ok=True)
        # Made under a hidden name, then renamed into place whole: systemd's
        # path unit watches term/ only, so a start.json written into a new
        # folder after it looked would wait for the next request.
        ready = TERM_DIR / f".{sid}.new"
        ready.mkdir(mode=0o700)
        write_private(ready / "start.json", json.dumps({"sid": sid, "rows": rows, "cols": cols, "created": time.time(), **({"dir": where} if where else {})}))
        os.rename(ready, TERM_DIR / sid)
        return self.send_json(200, {"sid": sid})

    def terminal_request(self, rest, body):
        """Closing a session without its connection (a window that isn't
        connected right now): the terminal host sees the close file."""
        sid, _, what = rest.partition("/")
        if not self.admin():
            return self.send_json(403, {"error": "admin mode is off", "admin": True})
        folder = terminal_folder(sid)
        if not folder:
            return self.send_json(404, {"error": "no such terminal"})
        if what != "close":
            return self.send(404, b"not found")
        terminal_append(folder / "close", b"")
        return self.send_json(200, {"ok": True})

    def websocket(self):
        """This request's connection as a WebSocket (RFC 6455's handshake),
        or None once an error has been sent."""
        key = self.headers.get("Sec-WebSocket-Key", "")
        try:
            good_key = len(base64.b64decode(key, validate=True)) == 16
        except ValueError:
            good_key = False
        if (self.headers.get("Upgrade", "").lower() != "websocket" or "upgrade" not in self.headers.get("Connection", "").lower()
                or self.headers.get("Sec-WebSocket-Version") != "13" or not good_key):
            self.send_json(400, {"error": "expected a WebSocket"})
            return None
        accept = base64.b64encode(hashlib.sha1(key.encode() + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest()).decode()
        self.protocol_version = "HTTP/1.1"  # browsers want a 1.1 status line for this one
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        self.close_connection = True  # after it, nothing else on this connection
        return WebSocket(self.rfile, self.connection)

    def terminal_connect(self, sid):
        """A Terminal window's connection to its session: admin mode, from
        adlerOS's own page (a WebSocket's Origin is the only word a browser
        gives on that, so it must be there)."""
        if self.cross_site() or not self.headers.get("Origin"):
            return self.send_json(403, {"error": "only adlerOS's own page can do that"})
        if not self.admin():
            return self.send_json(403, {"error": "admin mode is off", "admin": True})
        folder = terminal_folder(sid)
        if not folder:
            return self.send_json(404, {"error": "no such terminal"})
        ws = self.websocket()
        if ws:
            TerminalRelay(ws, folder, self.login_id).run()

    def set_admin(self, body):
        """Turning admin mode on takes your password, like sudo; off doesn't."""
        on = body.get("on")
        if not isinstance(on, bool):
            return self.send_json(400, {"error": "expected {\"on\": true|false}"})
        if on:
            client = self.client()
            wait = lockout_remaining(client)
            if wait:
                return self.send_json(429, {"error": "too many attempts", "retryAfter": wait})
            password = body.get("password")
            if not isinstance(password, str) or len(password) > 200 or not password_ok(password):
                record_failure(client)
                time.sleep(1)
                return self.send_json(401, {"error": "wrong password"})
        still_on = admin_switch(self.login_id, on)
        if not on and not still_on:
            close_terminals()  # you turned it off, and no other login has it on: its shells go too
        return self.send_json(200, {"ok": True, "admin": on, "adminLeft": admin_left(self.login_id)})

    def log_message(self, fmt, *args):
        sys.stderr.write(f"{self.client()} {fmt % args}\n")


# Renamed ids, in what was saved under the old (adlermd: Luna, since 2026-10-24):
# the dock's pins, the home screen's order. Once, as adlerOS starts.
RENAMED_IDS = {"adleros:adlermd": "adleros:luna"}


def migrate_settings():
    with _settings_lock:
        data = load_settings()
        text = json.dumps(data)
        new = text
        for old, now in RENAMED_IDS.items():
            new = new.replace(json.dumps(old), json.dumps(now))
        if new != text:
            write_private(SETTINGS_FILE, json.dumps(json.loads(new), indent=2))


def main():
    for folder in (ICONS, QUEUE, JOBS):
        folder.mkdir(parents=True, exist_ok=True)
    cpu_usage()  # first sample, so the first Settings view has a reading
    settings = load_settings()
    if settings.get("admin") is True and "adminUntil" not in settings:
        save_settings({"adminUntil": time.time() + ADMIN_SECONDS})  # on from before it timed out: from now
    threading.Thread(target=Watcher().run, name="watcher", daemon=True).start()
    threading.Thread(target=search_indexer, name="search", daemon=True).start()
    threading.Thread(target=maint_scheduler, name="maintenance", daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True
    print(f"adlerOS on :{PORT}, for {os.environ.get('ADLEROS_NETWORKS') or 'anyone'}" if ALLOWED_NETWORKS
          else f"adlerOS on :{PORT}", flush=True)
    migrate_settings()
    server.serve_forever()


if __name__ == "__main__":
    main()
