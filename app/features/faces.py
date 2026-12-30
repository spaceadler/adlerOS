"""Who a contact is among the people Immich knows by their face: the ones with
the same name, or whom you picked (data/contacts-faces.json: a contact's id ->
Immich's id of the person, or "" for "none of them")."""

import json
import re
import threading
import time
import unicodedata

from core.config import DATA
from core.util import write_private
from features.gallery import UUID_RE, immich_json

FILE = DATA / "contacts-faces.json"
FRESH = 300  # seconds Immich's list of people is kept
_lock = threading.Lock()
_people = {"at": 0.0, "all": []}


def called(name):
    """A name as it's compared: Zoë  BERG is zoë berg."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(name or ""))).strip().casefold()


def people(again=False):
    """Everybody in Immich who isn't hidden, those with a name first."""
    if again or time.monotonic() - _people["at"] > FRESH or not _people["at"]:
        found, page = [], 1
        while page:
            got = immich_json("people", {"withHidden": "false", "page": page, "size": 500})
            found += [{"id": p["id"], "name": (p.get("name") or "").strip()} for p in got.get("people") or []]
            page = page + 1 if got.get("hasNextPage") and page < 20 else 0
        found.sort(key=lambda p: not p["name"])
        _people.update(at=time.monotonic(), all=found)
    return _people["all"]


def picked():
    try:
        got = json.loads(FILE.read_text())
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def pick(key, person):
    """person: Immich's id, "" for none of them, None for whoever has the name."""
    if not isinstance(key, str) or not key.strip() or len(key) > 300:
        raise ValueError("Which contact?")
    if person and not (isinstance(person, str) and UUID_RE.match(person)):
        raise ValueError("Which person?")
    with _lock:
        kept = picked()
        if person is None:
            kept.pop(key, None)
        else:
            kept[key] = person
        write_private(FILE, json.dumps(kept))


def faces_of(key, name):
    """Immich's ids for a contact, the picked one or all with the name (Immich
    can have somebody twice)."""
    everybody, mine = people(), picked().get(key) if key else None
    if mine == "":
        return []
    if mine and any(p["id"] == mine for p in everybody):
        return [mine]
    want = called(name)
    return [p["id"] for p in everybody if p["name"] and called(p["name"]) == want]
