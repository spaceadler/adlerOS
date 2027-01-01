"""The AI connections you gave: a name, an address, a key (a server of your
own may need none) and a model. They're kept in data/ai.json, readable only by
you, and the page never gets a key back. One is in use, and only you switch:
when it doesn't work, no other is asked instead."""
import json
import secrets
import threading

from core.config import DATA
from core.util import write_private
from features import ai_talk

FILE, MOST = DATA / "ai.json", 20
_lock = threading.Lock()


def load():
    try:
        kept = json.loads(FILE.read_text())
    except (OSError, ValueError):
        kept = {}
    kept = kept if isinstance(kept, dict) else {}
    return {"connections": [c for c in kept.get("connections") or [] if isinstance(c, dict)], "inUse": kept.get("inUse"), "mayChange": kept.get("mayChange", True) is not False}


def save(kept):
    write_private(FILE, json.dumps(kept, indent=1, ensure_ascii=False))


def listed():
    kept = load()
    return {"connections": [{**{k: c[k] for k in ("id", "name", "format", "address", "model")}, "hasKey": bool(c.get("key"))} for c in kept["connections"]], "inUse": kept["inUse"], "mayChange": kept["mayChange"]}


def in_use():
    kept = load()
    found = next((c for c in kept["connections"] if c["id"] == kept["inUse"]), None)
    if not found:
        raise LookupError("Pick a connection to use first." if kept["connections"] else "Add a connection first.")
    return found


def given(body, kept, model=True):
    """A connection as the page sends it, checked. Without a key in it, the one
    that's kept stays, as long as it goes to the same place."""
    before = None
    if body.get("id"):
        before = next((c for c in kept["connections"] if c["id"] == body["id"]), None)
        if not before:
            raise ValueError("That connection isn't there any more.")
    got = {**(before or {}), **{k: body[k] for k in ("name", "format", "address", "model") if body.get(k) is not None}}
    if got.get("format") not in ai_talk.FORMATS:
        raise ValueError("format: openai or anthropic")
    address = ai_talk.good_address(got.get("address"), got["format"])
    name, its_model = " ".join(str(got.get("name") or "").split())[:60], str(got.get("model") or "").strip()
    if model and (not its_model or len(its_model) > 200 or not its_model.isprintable()):
        raise ValueError("Which model?")
    if body.get("key") is None:
        key = (before or {}).get("key") or ""
        if key and ai_talk.origin(address) != ai_talk.origin(before["address"]):
            raise ValueError("That's another address, so paste the key again.")
    else:
        key = str(body["key"]).strip()
    if len(key) > 1000 or not key.isascii() or key and not key.isprintable() or " " in key:
        raise ValueError("That doesn't look like a key.")
    return {"id": (before or {}).get("id"), "name": name or its_model, "format": got["format"], "address": address, "key": key, "model": its_model}


def keep(body):
    """A new connection, or with an id that one changed. The first is in use
    right away."""
    with _lock:
        kept = load()
        new = given(body, kept)
        if new["id"]:
            kept["connections"] = [new if c["id"] == new["id"] else c for c in kept["connections"]]
        else:
            if len(kept["connections"]) >= MOST:
                raise ValueError(f"There are {MOST} connections already.")
            new["id"] = secrets.token_hex(6)
            kept["inUse"] = kept["inUse"] if kept["connections"] else new["id"]
            kept["connections"].append(new)
        save(kept)
    return {**listed(), "id": new["id"]}


def use(which):
    with _lock:
        kept = load()
        if not any(c["id"] == which for c in kept["connections"]):
            raise ValueError("That connection isn't there any more.")
        save({**kept, "inUse": which})
    return listed()


def remove(which):
    """Takes one away. When it was in use, none is until you pick another."""
    with _lock:
        kept = load()
        save({**kept, "connections": [c for c in kept["connections"] if c["id"] != which], "inUse": None if kept["inUse"] == which else kept["inUse"]})
    return listed()


def may_change():
    return load()["mayChange"]


def let_change(on):
    """The one switch for all chats. Off: no tool that changes something is
    offered, and a yes to one that waits is refused."""
    if not isinstance(on, bool):
        raise ValueError("on: true or false")
    with _lock:
        save({**load(), "mayChange": on})
    return listed()


def test(body):
    """Whether a connection works, kept or not yet, in plain words."""
    connection = given(body, load())
    try:
        seconds = ai_talk.tried(connection)
    except ai_talk.Trouble as e:
        return {"ok": False, "said": str(e)}
    return {"ok": True, "said": f"It works. {connection['model']} answered after {seconds:g} seconds.", "seconds": seconds}


def models(body):
    try:
        return {"ok": True, "models": ai_talk.models(given(body, load(), model=False))}
    except ai_talk.Trouble as e:
        return {"ok": False, "said": str(e), "models": []}
