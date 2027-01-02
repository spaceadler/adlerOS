"""Music in the register: songs by their file in your music folder, albums by
who made them and what they're called, playlists by their file, all as Music
keeps them. When is the last time it played. Artists are in about and not
among the people, and titles are as whoever tagged the files wrote them.
Nothing happens here that's worth telling: what played is in between()."""
import re
import unicodedata

from features.music import music_dir, music_library, music_plays
from features.year_music import listens
from register import THEIRS, App, Thing, register
from register.shared import LONGEST, good, keyed, line, matching, said, within

FULL = 3  # different songs, and it's the album you heard


def library():
    if not music_dir()[1]:
        raise LookupError("no music folder")
    lib = music_library()
    if lib["songs"] is None:
        raise OSError("still looking through your songs for the first time")
    return lib


def norm(text):
    """As Music's muNorm (static/music/library.js)."""
    return re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", str(text or ""))).lower()


def album_key(s):
    """As Music's musicAlbumKey, or None for a song that's on none."""
    return f"{norm(s['albumArtist'] or next(iter(s['artists']), ''))}\x01{norm(s['album'])}" if s["album"] else None


def albums_of(songs):
    found = {}
    for s in songs:
        if album_key(s):
            found.setdefault(album_key(s), []).append(s)
    return found


def song(s, start=""):
    return Thing("song", keyed(s["id"]), line(s["title"], LONGEST), start=start, about=line(", ".join([*s["artists"], s["album"]]).strip(", ")))


def album(key, songs, start=""):
    return Thing("album", keyed(key), line(songs[0]["album"], LONGEST), start=start, about=line(songs[0]["albumArtist"]))


def every(viewer):
    lib, last = library(), music_plays().get("last") or {}
    at = lambda songs: said(max((last.get(s["id"]) or 0 for s in songs), default=0), viewer)
    return [*good(lambda a: album(*a, at(a[1])), albums_of(lib["songs"]).items()),
            *good(lambda p: Thing("playlist", keyed(p["id"]), line(p["name"], LONGEST), about=f"{len(p['items'])} song{'' if len(p['items']) == 1 else 's'}"), lib["playlists"]),
            *good(lambda s: song(s, at([s])), lib["songs"])]


def find(words, viewer):
    return matching(words, every(viewer))


def get(kind, key, viewer):
    return next((t for t in every(viewer) if (t.kind, t.key) == (kind, key)), None)


def between(first, last, viewer):
    """The albums you heard at least three songs of, then the songs, each once
    with the first time in these days, what played most on top. Songs that
    aren't in the library any more are left out, and so are playlists: when
    one played isn't kept."""
    songs, heard, on = {s["id"]: s for s in library()["songs"]}, {}, {}
    for p in listens(first, last, viewer)[0]:
        s = songs.get(p["item"])
        if s:
            one = heard.setdefault(s["id"], [0, p["at"], s])
            one[0] += p["times"]
    for times, at, s in heard.values():
        if album_key(s):
            one = on.setdefault(album_key(s), [0, at, []])
            one[0], one[1] = one[0] + times, min(one[1], at)
            one[2].append(s)
    full = sorted(((k, a) for k, a in on.items() if len(a[2]) >= FULL), key=lambda x: -x[1][0])
    return within(first, last, [*good(lambda x: album(x[0], x[1][2], said(x[1][1], viewer)), full),
                                *good(lambda x: song(x[2], said(x[1], viewer)), sorted(heard.values(), key=lambda x: -x[0]))])


register(App("music", ("song", "album", "playlist"), outside=THEIRS, find=find, get=get, between=between))
