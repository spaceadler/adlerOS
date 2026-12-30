"""What an AI may do with Sync: see Syncthing's folders and devices, what
changed and which conflicts there are, and pause, resume or rescan. It can't
add or remove anything, settle a conflict, or throw changes away. Hidden
files, ones named like a secret and the journal aren't listed."""
from mcp.ask import Failed, get, post
from mcp.registry import tool
from mcp.shared import SECRET, journal_place, short

from features.files import locate
from features.sync_conflicts import seen_folders


def shown(path):
    return not any(p.startswith(".") or SECRET.search(p) for p in path.split("/") if p)


def outside_journal():
    """A check for a file of a folder, that it isn't in the journal."""
    journal = journal_place()
    tops = {i: real for i, (_, _, real) in seen_folders().items()} if journal else {}
    return lambda folder, path: folder not in tops or not (tops[folder] / path).resolve().is_relative_to(journal)


def known(kind, given):
    """A folder's or device's id, given its id or its name."""
    found = [x["id"] for x in get("/api/sync/all")[kind] if given in (x["id"], x["name"])]
    if len(found) != 1:
        raise Failed(f"there's no {kind[:-1]} {given!r}. sync_status lists them" if not found else f"several {kind} are called {given!r}, so give its id")
    return found[0]


@tool("sync", "sync_status", "Folders and devices", "The folders Syncthing keeps in sync with how they are, and the devices with how much of it each has. state: ok, behind, paused, error, errors, or what it's doing.")
def sync_status(key):
    got = get("/api/sync/all")
    return {"folders": [{**short(f, "id", "name", "type", "state", "error", "files", "bytes", "need", "needBytes", "errors"), "last_change": f["last"]["at"], "devices": [d["name"] for d in f["devices"]]} for f in got["folders"]],
            "devices": [{**short(d, "id", "name", "connected", "paused", "seen", "way", "need", "needBytes"), "has_percent": None if d["has"] is None else round(d["has"], 1), "folders": [f["name"] for f in d["folders"]]} for d in got["devices"]],
            "asking": {"devices": [d["name"] for d in got["asking"]["devices"]], "folders": [f["name"] for f in got["asking"]["folders"]]}}


@tool("sync", "sync_folder", "One folder", "A folder in Syncthing: how much of it each device has, what's still missing here, and what can't be synced and why.", folder=("text", "Its id or name, from sync_status"))
def sync_folder(key, folder):
    f = get("/api/sync/folder", id=known("folders", folder))
    ok = outside_journal()
    files = lambda part: [x for x in f[part] if shown(x["path"]) and ok(f["id"], x["path"])]
    return {**short(f, "id", "name", "type", "state", "error", "files", "bytes", "need", "needBytes", "errors", "scanned"), "devices": [short(d, "name", "has", "needBytes", "remote") for d in f["devices"]], "missing": files("missing"), "wrong": files("wrong")}


@tool("sync", "sync_changes", "What changed lately", "Files that changed lately in the synced folders and on which device, since Syncthing started. No name of a device means this one.")
def sync_changes(key):
    ok = outside_journal()
    return {"changes": [short(c, "at", "name", "path", "did", "by") for c in get("/api/sync/changes")["changes"] if shown(c["path"]) and ok(c["folder"], c["path"])][:100]}


@tool("sync", "sync_conflicts", "Conflicts", "Files that two devices changed at once, with the one that was set aside. by: the device whose version has the file's name now. You settle them in Sync. looking: it's still going through the folders, so ask again in a minute.")
def sync_conflicts(key):
    got, journal = get("/api/sync/conflicts"), journal_place()
    open_ = lambda c: shown(c["path"]) and not (journal and locate(c["path"])[1].is_relative_to(journal))
    return {"looking": got["looking"], "conflicts": [short(c, "main", "path", "label", "when", "by") for c in got["items"] if open_(c)][:100]}


@tool("sync", "sync_rescan", "Look for changes", "Has Syncthing look through a folder for changes now, or through all of them.", change=True, folder_=("text", "Its id or name. All folders when left out"))
def sync_rescan(key, folder=""):
    return post("/api/sync/change", do="scan", folder=known("folders", folder) if folder else "")


@tool("sync", "sync_pause", "Pause or resume", "Pauses syncing or lets it go on, for one folder or one device.", change=True, pause=("yes", "true pauses, false resumes"), folder_=("text", "The folder's id or name"), device_=("text", "Or the device's"))
def sync_pause(key, pause, folder="", device=""):
    if bool(folder) == bool(device):
        raise Failed("give a folder or a device")
    return post("/api/sync/change", do="pause" if pause else "resume", **({"folder": known("folders", folder)} if folder else {"device": known("devices", device)}))
