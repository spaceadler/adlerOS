"""Luna: its vaults, a vault's index, search in it, and renames that keep
links working."""
import functools

from web.router import get, post

from core.settings import load_settings, save_settings
from features.files import WRITABLE, good_name, locate, place_path
from features.notes import default_vault, vault_index, vault_list, vault_list_note, vault_rename, vault_search
from features.search import _search_wake


def changes_notes(answer):
    """A change that may change what search should find."""
    @functools.wraps(answer)
    def changing(req):
        _search_wake.set()
        return answer(req)
    return changing


@get("/api/notes/vaults", storage=True)
def vaults(req):
    current = load_settings().get("vault")
    found = vault_list()
    return req.send_json(200, {"vaults": [{"path": v, "name": v.rstrip("/").rsplit("/", 1)[-1], "default": v == default_vault()}
                                          for v in found],
                               "current": current if current in found else (found[0] if found else None)})


@get("/api/notes/index", storage=True)
def index(req):
    found = vault_index(req.arg("vault"))
    return req.send_json(200, found) if found else req.send_json(404, {"error": "no such vault"})


@get("/api/notes/search", storage=True)
def search(req):
    return req.send_json(200, {"hits": vault_search(req.arg("vault"), req.arg("q")[:200])})


@post("/api/notes/rename", storage=True)
@changes_notes
def rename(req):
    body = req.body
    vault, old, new = body.get("vault"), body.get("from"), body.get("to")
    if not all(isinstance(x, str) and 0 < len(x) < 2000 for x in (vault, old, new)):
        return req.send_json(400, {"error": "expected vault, from and to"})
    result = vault_rename(vault, old, new, links=body.get("links") is not False)
    return req.send_json(200 if result.get("ok") else 409, result)


@post("/api/notes/list", storage=True)
def list_note(req):
    vault, path = req.body.get("vault"), req.body.get("path")
    if not all(isinstance(x, str) and 0 < len(x) < 2000 for x in (vault, path)):
        return req.send_json(400, {"error": "expected vault and path"})
    result = vault_list_note(vault, path)
    return req.send_json(200 if result.get("ok") else 409, result)


@post("/api/notes/vaults", storage=True)
@changes_notes
def choose_vault(req):
    # {"use": path}, {"add": path}, {"remove": path}, or {"create": {"in": folder, "name": name}}.
    body = req.body
    saved = [v for v in load_settings().get("vaults") or [] if isinstance(v, str)]
    if "create" in body:
        c = body["create"] if isinstance(body["create"], dict) else {}
        place, parent = locate(c.get("in", ""))
        if not parent or not parent.is_dir() or place not in WRITABLE or not good_name(c.get("name")):
            return req.send_json(400, {"error": "a folder in your Desktop or User, and a name without /"})
        real = parent / c["name"]
        if real.exists():
            return req.send_json(409, {"error": "there's one by that name already"})
        (real / ".obsidian").mkdir(parents=True)  # a vault to Obsidian too
        body = {"add": place_path(place, real), "use": True}
    path = body.get("add") or body.get("remove") or body.get("use")
    if not isinstance(path, str):
        return req.send_json(400, {"error": "expected a vault"})
    if body.get("add"):
        place, real = locate(path)
        if not real or not real.is_dir():
            return req.send_json(400, {"error": "that isn't a folder"})
        path = place_path(place, real)
        saved = [*[v for v in saved if v != path], path][-20:]
        save_settings({"vaults": saved, **({"vault": path} if body.get("use") else {})})
    elif body.get("remove"):
        save_settings({"vaults": [v for v in saved if v != path]})  # the folder itself stays
    else:
        if path not in vault_list():
            return req.send_json(400, {"error": "not one of your vaults"})
        save_settings({"vault": path})
    return req.send_json(200, {"ok": True, "vault": path})
