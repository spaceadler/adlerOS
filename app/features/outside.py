"""Requests to addresses that come from outside (a station's playlist, a
channel list, a redirect): what's on the internet can't lead adlerOS into
your own network."""
import http.client
import ipaddress
import socket
import urllib.parse
import urllib.request


def _public(url):
    """Whether an address is out on the internet: not this machine, its
    network or the tailnet (a directory's entry could point anywhere)."""
    try:
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return False
        found = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except (OSError, ValueError, UnicodeError):
        return False
    return bool(found) and all(ipaddress.ip_address(a[4][0].split("%")[0]).is_global for a in found)


class _Trail:
    """One request and its redirects: outside, once any of it was on the internet."""

    def __init__(self, outside):
        self.outside = outside

    def arrived(self, sock):
        """Checked on the connection itself, before anything is asked: a name
        can be looked up twice and answer differently."""
        peer = ipaddress.ip_address(sock.getpeername()[0].split("%")[0])
        if (getattr(peer, "ipv4_mapped", None) or peer).is_global:
            self.outside = True
        elif self.outside:
            raise OSError("it leads to an address that isn't on the internet")


def _checked(kind, trail):
    class Connection(kind):
        def connect(self):
            super().connect()
            try:
                trail.arrived(self.sock)
            except OSError:
                self.close()
                raise
    return Connection


class _Http(urllib.request.HTTPHandler):
    def __init__(self, trail):
        super().__init__()
        self.trail = trail

    def http_open(self, req):
        return self.do_open(_checked(http.client.HTTPConnection, self.trail), req)


class _Https(urllib.request.HTTPSHandler):
    def __init__(self, trail):
        super().__init__()
        self.trail = trail

    def https_open(self, req):
        return self.do_open(_checked(http.client.HTTPSConnection, self.trail), req)


def open_outside(request, timeout, outside=False):
    """A request opened: (response, outside). Yours may be to your own
    network, and lead anywhere from there. Once it has been on the internet
    (or outside: its address came from there) it can't lead into your
    network: OSError. Pass outside on with any address the answer names."""
    trail = _Trail(outside)
    r = urllib.request.build_opener(_Http(trail), _Https(trail)).open(request, timeout=timeout)
    return r, trail.outside
