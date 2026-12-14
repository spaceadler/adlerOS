"""Your settings (data/settings.json): read, changed a few keys at a
time, and renamed ids moved on once at start; install settings from
adlerOS's .env; your name, web search and this machine's address."""
import json
import os
import socket
import threading

from core.config import HOMELAB_ENV, HOMELAB_MODE, OWNER_NAME, SETTINGS_FILE, STANDALONE_ENV
from core.util import read_env_file, write_private
from features.apps import installed_apps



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


def install_setting(key, default=""):
    """KEY from the install's settings file (homelab.env, or adlerOS's .env)."""
    env = read_env_file(HOMELAB_ENV) if HOMELAB_MODE else read_env_file(STANDALONE_ENV) if STANDALONE_ENV.is_file() else os.environ
    return (env.get(key) or default).strip()


def local_address():
    """This machine, as adlerOS reaches its apps: its Tailscale address (TS_IP
    in a homelab, ADLEROS_HOST standalone), never loopback."""
    return (install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")) or socket.gethostname()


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
