"""Torrents: what's in qBittorrent, adding to it and changing it."""
import json
import urllib.error

from features import torrents
from web.router import get, post

WHY = {"refused": "qBittorrent refused the login. adlerOS won't try it again by itself, since qBittorrent locks out whoever gets it wrong a few times.",
       "banned": "qBittorrent has locked adlerOS out for a while, after too many wrong passwords. It lets it in again after an hour, or once qBittorrent is restarted."}


def answered(req, find):
    try:
        return req.send_json(200, find())
    except torrents.Refused as e:
        return req.send_json(409, {"error": WHY[str(e)], "why": str(e)})
    except torrents.Gone as e:
        return req.send_json(404, {"error": str(e)})
    except (KeyError, IndexError, json.JSONDecodeError):
        return req.send_json(502, {"error": "qBittorrent answered something else than expected."})
    except LookupError as e:
        return req.send_json(409, {"error": f"{e.args[0]}.".replace("..", "."), "why": "nologin"})
    except urllib.error.HTTPError as e:
        said = {403: "qBittorrent doesn't allow that.", 404: "It isn't in qBittorrent any more.", 409: "qBittorrent didn't take that. What it's about may not be there yet."}
        return req.send_json(404 if e.code == 404 else 502, {"error": said.get(e.code, f"qBittorrent said {e.code}.")})
    except OSError:
        return req.send_json(502, {"error": "qBittorrent didn't answer."})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/torrents/status")
def status(req):
    return req.send_json(200, torrents.status())


@get("/api/torrents")
def everything(req):
    """All of them, the categories and tags, and the speeds."""
    return answered(req, torrents.torrents)


@get("/api/torrents/one")
def one(req):
    """?id=: one, with its files, trackers and numbers."""
    return answered(req, lambda: torrents.torrent(req.arg("id")))


@get("/api/torrents/place")
def place(req):
    """?id=: the folder of a finished one in My Computer, null when it isn't there."""
    return answered(req, lambda: torrents.place(req.arg("id")))


@post("/api/torrents/add", body=16 * 1024 * 1024)
def add(req):
    """{link or file, folder, category, paused} (features/torrents.py)."""
    return answered(req, lambda: torrents.add(req.body))


@post("/api/torrents/change", body=262144)
def change(req):
    """{do: pause|resume|recheck|queue|limits|category|tag|delete|file|slow|speed|…}."""
    return answered(req, lambda: torrents.change(req.body))


@post("/api/torrents/again")
def again(req):
    """Tries a login that was refused once more."""
    return req.send_json(200, torrents.again())


@post("/api/torrents/connect")
def connect(req):
    """{user, password, url?}: kept once it works; empty ones disconnect."""
    try:
        return req.send_json(200, torrents.connect(str(req.body.get("user") or "").strip(), str(req.body.get("password") or ""), str(req.body.get("url") or "")))
    except torrents.Refused as e:
        return req.send_json(400, {"error": "qBittorrent refused that login." if str(e) == "refused" else WHY["banned"]})
    except LookupError as e:
        return req.send_json(409, {"error": str(e.args[0])})
    except urllib.error.HTTPError as e:
        return req.send_json(400 if e.code == 404 else 502, {"error": "Something answers there, but it isn't qBittorrent." if e.code == 404 else "That address sends on to another one. Give the one qBittorrent ends up at in your browser." if 300 <= e.code < 400 else f"qBittorrent said {e.code}."})
    except OSError:
        return req.send_json(502, {"error": "qBittorrent didn't answer at that address."})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
