"""Every address adlerOS answers, and the function that answers it.

Each file in routes/ claims its own addresses:

    @get("/api/music/library", storage=True)
    def library(req):
        return req.send_json(200, {...})

An address ending in "/" (but "/" itself) takes everything under it: what
follows is req.rest.
The request handler (web/handler.py) checks what a route asks for before
calling it:

    public   anyone may ask, logged in or not (the lock screen's own)
    admin    only while admin mode is on
    storage  only with a storage folder mounted
    body     the biggest JSON body a POST may send, in bytes (req.body);
             0: the route reads the body itself
"""
from dataclasses import dataclass
from typing import Callable

_routes = {}  # (method, address) -> Route


@dataclass(frozen=True)
class Route:
    answer: Callable
    public: bool = False
    admin: bool = False
    storage: bool = False
    body: int = 4096


def route(method, address, **options):
    def claim(answer):
        if (method, address) in _routes:
            raise ValueError(f"{method} {address} is claimed twice")
        _routes[method, address] = Route(answer, **options)
        return answer
    return claim


def get(address, **options):
    return route("GET", address, **options)


def post(address, **options):
    return route("POST", address, **options)


def put(address, **options):
    return route("PUT", address, body=0, **options)


def find(method, path):
    """(the route, the rest of the path) for a request, or (None, "")."""
    if (method, path) in _routes:
        return _routes[method, path], ""
    # The longest address ending in "/" that the path starts with.
    under = (a for m, a in _routes if m == method and a.endswith("/") and a != "/")
    for address in sorted(under, key=len, reverse=True):
        if path.startswith(address) and len(path) > len(address):
            return _routes[method, address], path[len(address):]
    return None, ""
