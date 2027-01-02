"""The map's one file, piece by piece, and what it covers."""
from features.map_file import map_now, map_path
from web.router import get


@get("/api/map")
def the_map(req):
    return req.send_json(200, map_now())


@get("/api/map/file/")
def piece(req):
    """Its address has the file's time and size in it, so a browser may keep a piece."""
    path = map_path(req.rest)
    if not path:
        return req.send_json(404, {"error": "no such map"})
    return req.send_file_stream(path, inline=False, cache="private, max-age=604800")
