"""Where everything is, and the fixed numbers: adlerOS's folders and
files (from the environment compose hands in), the login's cookie and
timings, file types the page is served, the pages' security policies."""
import os
import re
from pathlib import Path



STATIC = Path(__file__).resolve().parents[1] / "static"  # app/static
# The release this is (git tag v<it>); shown in Settings.
ADLEROS_VERSION = "1.3.0"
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
DOCK_ICONS = ("app-drawer", "app-store", "settings", "live-usage", "files", "terminal", "notepad", "luna", "music", "podcasts", "books", "videos", "gallery", "documents", "calendar", "tasks", "contacts", "mail", "news", "hass", "calculator", "voice-memos", "journal", "iptv", "clock", "phone", "navigate")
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
# off: the page's scripts and styles go out one by one, not joined (web/joined.py).
BUNDLE = os.environ.get("ADLEROS_BUNDLE", "").strip().lower() not in ("off", "0", "false", "no")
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
