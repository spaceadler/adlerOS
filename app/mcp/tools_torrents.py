"""What an AI may do with Torrents: see what's in qBittorrent, add to it,
pause and go on. It can't delete, and of a tracker it only gets the name,
since the rest of the address can be your key to it."""
import urllib.parse

from mcp.ask import Failed, get, post
from mcp.registry import tool
from mcp.shared import cut, short

ONE = ("text", "Its id, from torrents_list")
SHOWN = ("id", "name", "state", "done", "size", "down", "up", "eta", "category", "tags")


def line(t):
    return {**short(t, *SHOWN), "percent": int(t["progress"] * 100)}


@tool("torrents", "torrents_list", "Torrents", "What's in qBittorrent, the newest first: the state, how far it is, speeds in bytes a second and seconds left. With the overall speeds and free space.",
      words_=("text", "What to look for in names, categories and tags"), show_=("text", "all, downloading, done or paused. All when left out"))
def torrents_list(key, words="", show="all"):
    if show not in ("all", "downloading", "done", "paused"):
        raise Failed("show: all, downloading, done or paused")
    got, said = get("/api/torrents"), words.lower().split()
    fits = {"all": lambda t: True, "downloading": lambda t: not t["done"] and not t["stopped"], "done": lambda t: t["done"], "paused": lambda t: t["stopped"]}[show]
    found = [t for t in sorted(got["torrents"], key=lambda t: -t["added"]) if fits(t) and all(w in " ".join([t["name"], t["category"], *t["tags"]]).lower() for w in said)]
    return {"total": len(found), "torrents": [line(t) for t in found[:100]], "categories": [c["name"] for c in got["categories"]], "tags": got["tags"], "speed": short(got["speed"], "down", "up", "slow", "free")}


@tool("torrents", "torrents_read", "One torrent", "A torrent's files, trackers and numbers.", id=ONE)
def torrents_read(key, id):
    t = get("/api/torrents/one", id=id)
    return {**line(t), **short(t, "folder", "ratio", "downloaded", "uploaded", "seeds", "seedsAll", "peers", "peersAll", "downLimit", "upLimit"), "comment": cut(t["comment"]), "filesInAll": len(t["files"]),
            "files": [{"name": f["name"], "size": f["size"], "percent": int(f["progress"] * 100), **({} if f["priority"] else {"skipped": True})} for f in t["files"][:300]],
            "trackers": [{"name": urllib.parse.urlsplit(x["url"]).hostname or "", "state": x["state"]} for x in t["trackers"] if not x["found"]]}


@tool("torrents", "torrents_add", "Add a torrent", "Adds a torrent to qBittorrent, by its magnet link or the address of a .torrent file on the internet.", change=True,
      link=("text", "A magnet link, or an address that starts with https://"), category_=("text", "A category for it"), paused_=("yes", "Add it without starting it"))
def torrents_add(key, link, category="", paused=False):
    return post("/api/torrents/add", link=link, category=category, paused=paused, outside=True)


@tool("torrents", "torrents_pause", "Pause a torrent", "Pauses a torrent. torrents_resume goes on with it.", change=True, id=ONE)
def torrents_pause(key, id):
    return post("/api/torrents/change", do="pause", ids=[id])


@tool("torrents", "torrents_resume", "Go on with a torrent", "Goes on with a paused torrent.", change=True, id=ONE)
def torrents_resume(key, id):
    return post("/api/torrents/change", do="resume", ids=[id])
