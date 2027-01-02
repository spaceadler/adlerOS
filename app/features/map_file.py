"""The map: one file of OpenStreetMap in data/maps/, which agent/get-map.sh
fetches. Nothing is asked of it here but what it covers. The browser reads the
pieces it needs and draws them (static/map-ground.js)."""
import re
import struct

from core.config import DATA

FOLDER = DATA / "maps"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}\.pmtiles")
HEAD = 127  # bytes: the whole header of PMTiles' version 3


def map_path(name):
    """A map's file by its name, or None. Only a plain file in the folder itself."""
    if not isinstance(name, str) or not NAME.fullmatch(name):
        return None
    path = FOLDER / name
    return path if path.is_file() and not path.is_symlink() else None


def covers(path):
    """{bounds: [west, south, east, north], minzoom, maxzoom} from a file's
    first bytes. ValueError when it isn't a map of this kind, or isn't whole."""
    with open(path, "rb") as f:
        head = f.read(HEAD)
    if len(head) < HEAD or head[:8] != b"PMTiles\x03" or head[99] != 1:  # 1: streets and names as shapes, not pictures
        raise ValueError("not a PMTiles file with a vector map in it")
    offsets = struct.unpack("<8Q", head[8:72])
    if max(offsets[i] + offsets[i + 1] for i in (0, 2, 4, 6)) > path.stat().st_size:
        raise ValueError("the file isn't whole")
    west, south, east, north = (n / 1e7 for n in struct.unpack("<4i", head[102:118]))
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("it doesn't say what it covers")
    return {"bounds": [west, south, east, north], "minzoom": head[100], "maxzoom": head[101]}


def map_now():
    """{file, wrong}: the newest map there is, and the names of files that
    can't be used."""
    found, wrong = [], []
    for path in FOLDER.glob("*.pmtiles") if FOLDER.is_dir() else ():
        try:
            if map_path(path.name) is None:
                raise ValueError("a name that can't be used")
            stat = path.stat()
            found.append((stat.st_mtime_ns, {"name": path.stem, "url": f"/api/map/file/{path.name}?v={stat.st_mtime_ns:x}-{stat.st_size:x}", "size": stat.st_size, "at": int(stat.st_mtime), **covers(path)}))
        except (OSError, ValueError, struct.error):
            wrong.append(path.name[:100])
    return {"file": max(found, key=lambda f: f[0])[1] if found else None, "wrong": sorted(wrong)}
