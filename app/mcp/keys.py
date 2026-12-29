"""The keys an AI comes with: each one's name, which apps it may see and
whether it may change things. Only a key's hash is kept (data/mcp.json).
What was changed with them is in data/mcp-log.json, for Settings to show."""
import hashlib
import hmac
import json
import secrets
import threading
import time

from core.config import DATA
from core.util import write_private

KEYS_FILE, LOG_FILE = DATA / "mcp.json", DATA / "mcp-log.json"
MOST, LOGGED = 30, 200
A_MINUTE = 120  # tool calls a key may make in a minute
_lock = threading.Lock()
_calls = {}  # key id -> [when]


def load(file):
    try:
        got = json.loads(file.read_text())
    except (OSError, ValueError):
        return []
    return [k for k in got if isinstance(k, dict)] if isinstance(got, list) else []


def hashed(key):
    return hashlib.sha256(key.encode("utf-8", "replace")).hexdigest()


def listed():
    return [{k: v for k, v in key.items() if k != "hash"} for key in load(KEYS_FILE)]


def make(name, apps, change, known):
    """A new key, in full only this once."""
    name = " ".join(str(name or "").split())[:60]
    if not name:
        raise ValueError("Give it a name.")
    if not isinstance(apps, list) or not apps or not all(a in known for a in apps):
        raise ValueError("Pick what it may see.")
    text = f"adl_{secrets.token_urlsafe(32)}"
    with _lock:
        keys = load(KEYS_FILE)
        if len(keys) >= MOST:
            raise ValueError(f"There are {MOST} keys already.")
        key = {"id": secrets.token_hex(6), "name": name, "hash": hashed(text), "apps": [a for a in known if a in apps], "change": change is True, "made": int(time.time()), "used": 0}
        write_private(KEYS_FILE, json.dumps([*keys, key], indent=1, ensure_ascii=False))
    return {"key": text, "id": key["id"]}


def remove(key_id):
    with _lock:
        write_private(KEYS_FILE, json.dumps([k for k in load(KEYS_FILE) if k["id"] != key_id], indent=1, ensure_ascii=False))


def whose(text):
    """The key this is, or None. When it was last used is kept to the hour."""
    given = hashed(text)
    with _lock:
        keys = load(KEYS_FILE)
        found = next((k for k in keys if hmac.compare_digest(k.get("hash", ""), given)), None)
        if found and time.time() - found["used"] > 3600:
            found["used"] = int(time.time())
            write_private(KEYS_FILE, json.dumps(keys, indent=1, ensure_ascii=False))
    return found


def too_many(key_id):
    now = time.monotonic()
    with _lock:
        recent = _calls[key_id] = [t for t in _calls.get(key_id, []) if now - t < 60] + [now]
        return len(recent) > A_MINUTE


def log(key, tool, about):
    with _lock:
        write_private(LOG_FILE, json.dumps([{"at": int(time.time()), "by": key["name"], "tool": tool, "about": about[:200]}, *load(LOG_FILE)][:LOGGED], indent=1, ensure_ascii=False))


def logged():
    return load(LOG_FILE)
