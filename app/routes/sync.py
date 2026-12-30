"""Sync: Syncthing's folders and devices, what changed lately, and conflicts."""
import json
import urllib.error

from features import sync_conflicts, syncthing
from web.router import get, post


def answered(req, find):
    try:
        got = find()
    except LookupError as e:
        return req.send_json(409, {"error": "Syncthing isn't connected."}) if not isinstance(e, (KeyError, IndexError)) else req.send_json(502, {"error": "Syncthing answered something else than expected."})
    except urllib.error.HTTPError as e:
        return req.send_json(502, {"error": "Syncthing refused the key." if e.code in (401, 403) else syncthing.why(e)[:300]})
    except urllib.error.URLError:
        return req.send_json(502, {"error": "Syncthing didn't answer."})
    except (json.JSONDecodeError, AttributeError):
        return req.send_json(502, {"error": "Syncthing answered something else than expected."})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:300]})
    except OSError as e:
        return req.send_json(502, {"error": f"It didn't work: {e.strerror or 'no answer'}."})
    return req.send_json(200, got)


@get("/api/sync/status")
def status(req):
    return req.send_json(200, syncthing.syncthing_status())


@get("/api/sync/all")
def everything(req):
    """The folders, the devices, and who asks to be let in."""
    return answered(req, syncthing.everything)


@get("/api/sync/folder")
def folder(req):
    """?id=: one folder, with what's missing and who has it. at: where it is in Files."""
    def find():
        got = syncthing.folder(req.arg("id"))
        return {**got, "at": (sync_conflicts.seen_folders().get(got["id"]) or (None, None))[1]}
    return answered(req, find)


@get("/api/sync/changes")
def changes(req):
    return answered(req, syncthing.changes)


@get("/api/sync/conflicts", storage=True)
def conflicts(req):
    """?again=1: a new look round first. looking: one is going on."""
    return answered(req, lambda: syncthing.syncthing()[1] and sync_conflicts.conflicts(req.arg("again") == "1") or not_there())


def not_there():
    raise LookupError("not connected")


@get("/api/sync/conflict", storage=True)
def conflict(req):
    """?path=: both of them, side by side when they're text."""
    return answered(req, lambda: sync_conflicts.pair(req.arg("path")))


@post("/api/sync/keep", storage=True, body=16384)
def keep(req):
    """{path, which: now|aside, seen: {now, aside}}: the other one goes to the Trash."""
    return answered(req, lambda: sync_conflicts.keep_one(req.body.get("path"), req.body.get("which"), req.body.get("seen")))


@post("/api/sync/change", body=262144)
def change(req):
    """{do: pause|resume|scan|add-device|…} (features/syncthing.py). A folder made
    anywhere on the machine is as much as writing there, so it's for admin mode."""
    if req.body.get("do") == "accept-folder" and req.body.get("path") and not req.admin():
        return req.send_json(403, {"error": "A new folder on this machine needs admin mode. Switch it on in Settings.", "admin": True})
    return answered(req, lambda: syncthing.change(req.body))


@post("/api/sync/connect")
def connect(req):
    """{key, url?}: Syncthing's API key, kept once it works; an empty one disconnects."""
    try:
        return req.send_json(200, syncthing.syncthing_connect(str(req.body.get("key") or "").strip(), str(req.body.get("url") or "")))
    except LookupError as e:
        return req.send_json(409, {"error": str(e.args[0])})
    except urllib.error.HTTPError as e:
        said = {401: "Syncthing refused that key.", 403: "Syncthing refused that key.", 404: "Something answers there, but it isn't Syncthing."}
        return req.send_json(400 if e.code in said else 502, {"error": said.get(e.code) or ("That address sends on to another one. Give the one Syncthing ends up at in your browser." if 300 <= e.code < 400 else f"Syncthing said {e.code}.")})
    except OSError:
        return req.send_json(502, {"error": "Syncthing didn't answer at that address."})
    except ValueError as e:
        return req.send_json(400, {"error": "Something answers there, but it isn't Syncthing." if isinstance(e, json.JSONDecodeError) else str(e)})
