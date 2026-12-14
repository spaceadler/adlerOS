"""Music: the library, a song's tags, cover and lyrics, an .m3u8 anywhere,
plays and favorites (kept in Navidrome too, when it's connected), and
playlists to make, change and delete. The radio is routes/radio.py."""
import json
import re

from web.router import get, post

from features.files import WRITABLE, good_name, locate, to_trash
from features.music import (MUSIC_SUFFIXES, PLAYLIST_SUFFIXES, _music, _music_lock, music_cover, music_dir,
                            music_item, music_library, music_lyrics, music_played, music_played_list,
                            music_playlist, music_plays, music_track, write_playlist)
from features.navidrome import (music_counts, music_favorite, music_favorites, navidrome_scrobble,
                                navidrome_sync)

CHANGE = 2 * 1024 * 1024  # a playlist's JSON: thousands of songs


@get("/api/music/navidrome", storage=True)
def navidrome(req):
    """Whether Music is connected to Navidrome (and if not, why not), with
    its stars and plays brought over."""
    status = navidrome_sync()
    return req.send_json(200, {**status, "favorites": music_favorites()["songs"], "counts": music_counts(music_plays())})


@get("/api/music/library", storage=True)
def library(req):
    lib = music_library()
    if lib["songs"] is None:
        return req.send_json(200, {"scanning": True, "done": lib["done"], "total": lib["total"], "dir": lib["dir"]})
    plays = music_plays()
    return req.send_gzipped(json.dumps({"dir": lib["dir"], "found": bool(lib["top"]), "songs": lib["songs"], "playlists": lib["playlists"],
                                        "scanning": lib["scanning"], "plays": {**plays, "counts": music_counts(plays)},
                                        "favorites": music_favorites()["songs"]}, separators=(",", ":")).encode())


@get("/api/music/track", storage=True)
def track(req):
    song = music_track(req.arg("id"))
    return req.send_json(200, song) if song else req.send_json(404, {"error": "not a song adlerOS can play"})


@get("/api/music/playlist", storage=True)
def playlist(req):
    """An .m3u8 anywhere in your files, with the songs it names."""
    place, real = locate(req.arg("path"))
    if not real or not real.is_file() or real.suffix.lower() not in PLAYLIST_SUFFIXES:
        return req.send_json(404, {"error": "no such playlist"})
    lib = music_library()
    known = {s["id"]: s for s in lib["songs"] or []}
    found = music_playlist(real, music_dir()[1], None)
    extra = {i: t for i in found["items"] if i not in known for t in [music_track(i)] if t}
    return req.send_json(200, {**found, "items": [i for i in found["items"] if i in known or i in extra], "songs": extra})


def song_file(req):
    real, _ = music_item(req.arg("id"))
    return real if real and real.suffix.lower() in MUSIC_SUFFIXES else None


@get("/api/music/cover", storage=True)
def cover(req):
    real = song_file(req)
    if not real:
        return req.send_json(404, {"error": "no such song"})
    found = music_cover(real)
    if not found:
        return req.send(404, b"no cover")
    return req.send(200, found[1], found[0], [("Cache-Control", "private, max-age=604800")], csp="default-src 'none'; sandbox")


@get("/api/music/lyrics", storage=True)
def lyrics(req):
    real = song_file(req)
    if not real:
        return req.send_json(404, {"error": "no such song"})
    return req.send_json(200, music_lyrics(real) or {"text": None})


def now_playing(req, done):
    real, sid = music_item(req.body.get("id"))
    if not real:
        return req.send_json(404, {"error": "no such song"})
    if done:
        music_played(sid)
    navidrome_scrobble(sid, played=done)
    return req.send_json(200, {"ok": True})


@post("/api/music/played", storage=True, body=CHANGE)
def played(req):
    return now_playing(req, done=True)


@post("/api/music/playing", storage=True, body=CHANGE)
def playing(req):
    return now_playing(req, done=False)


@post("/api/music/played-list", storage=True, body=CHANGE)
def played_list(req):
    kind, key = req.body.get("kind"), req.body.get("key")
    if kind not in ("album", "playlist", "station") or not isinstance(key, str) or not 0 < len(key) <= 1000 \
            or (kind == "station" and not re.fullmatch(r"[0-9a-f]{1,32}", key)):
        return req.send_json(400, {"error": "an album, a playlist or a station, by its key"})
    music_played_list(kind, key)
    return req.send_json(200, {"ok": True})


@post("/api/music/favorite", storage=True, body=CHANGE)
def favorite(req):
    real, sid = music_item(req.body.get("id"))
    if not real or sid.startswith("/"):
        return req.send_json(404, {"error": "only songs in your music folder can be favorites"})
    music_favorite(sid, bool(req.body.get("on")))
    return req.send_json(200, {"ok": True})


def playlist_file(pid, virtual):
    """(real file, place) for a playlist's id, if it may change."""
    if not isinstance(pid, str) or not pid:
        return None, None
    place, real = locate(pid if pid.startswith("/") else f"{virtual}/{pid}")
    if not real or not real.is_file() or real.suffix.lower() not in PLAYLIST_SUFFIXES or place not in WRITABLE:
        return None, None
    return real, place


@post("/api/music/playlists", storage=True, body=CHANGE)
def playlists(req):
    """{save: {id, name, items}} (no id: a new one) or {delete: id}."""
    body = req.body
    virtual, top = music_dir()
    lib = music_library()
    songs = {s["id"]: s for s in lib["songs"] or []}
    if "delete" in body:
        real, place = playlist_file(body.get("delete"), virtual)
        if not real:
            return req.send_json(404, {"error": "no such playlist"})
        to_trash(place, real)
        with _music_lock:
            _music["playlists"] = [p for p in _music["playlists"] if p["id"] != body["delete"]]
            _music["at"] = 0
        return req.send_json(200, {"ok": True})
    save = body.get("save") if isinstance(body.get("save"), dict) else None
    if not save or not isinstance(save.get("items"), list) or not all(isinstance(i, str) for i in save["items"]):
        return req.send_json(400, {"error": "expected {save: {id, name, items}} or {delete: id}"})
    name = save.get("name")
    if not good_name(name) or len(name) > 200:
        return req.send_json(400, {"error": "a name, without /"})
    if save.get("id"):
        real, place = playlist_file(save["id"], virtual)
        if not real:
            return req.send_json(404, {"error": "no such playlist"})
        if name != real.stem:
            moved = real.with_name(name + real.suffix)
            if moved.exists():
                return req.send_json(409, {"error": "there's a playlist by that name already"})
            real.rename(moved)
            real = moved
    else:
        if not top:
            return req.send_json(404, {"error": f"there's no music folder ({virtual})"})
        real = top / f"{name}.m3u8"
        if real.exists():
            return req.send_json(409, {"error": "there's a playlist by that name already"})
    write_playlist(real, save["items"][:20000], songs)
    found = music_playlist(real, top, None)
    with _music_lock:
        _music["playlists"] = [*[p for p in _music["playlists"] if p["id"] not in (found["id"], save.get("id"))], found]
        _music["at"] = 0
    return req.send_json(200, found)
