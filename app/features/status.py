"""Whether each app answers (its port, checked in parallel, kept 10
seconds)."""
import socket
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from core.config import STATUS_TTL
from core.settings import local_address



_status = {}
_status_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=16)


def _up(target):
    """Whether it answers: a port (a number) at this machine's address, or a
    name (an app served only over HTTPS) at port 443 there, asked for that
    name: any answer but a proxy's 5xx (its app is down) is up."""
    host = local_address()
    try:
        if isinstance(target, int):
            with socket.create_connection((host, target), timeout=0.8):
                return True
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE  # only whether it answers
        with socket.create_connection((host, 443), timeout=0.8) as raw, context.wrap_socket(raw, server_hostname=target) as tls:
            tls.settimeout(2)
            tls.sendall(f"HEAD / HTTP/1.1\r\nHost: {target}\r\nConnection: close\r\n\r\n".encode())
            status = tls.recv(64).split(b" ", 2)
            return len(status) > 1 and status[1].isdigit() and int(status[1]) < 500
    except OSError:
        return False


def app_status(apps):
    """{app id: up?}: whether each app's port answers (or its HTTPS name, for
    one bound to loopback). An imported app with no port can't be checked,
    so it counts as up."""
    up = port_status({a.get("check") or a["port"] for a in apps if a.get("check") or a["port"]})
    return {a["id"]: up[a.get("check") or a["port"]] if a.get("check") or a["port"] else True for a in apps}


def port_status(ports):
    """{port (or HTTPS name): up?} for each, checked in parallel, cached STATUS_TTL."""
    now = time.monotonic()
    with _status_lock:
        result = {p: up for p, (at, up) in _status.items() if p in ports and now - at < STATUS_TTL}
    todo = [p for p in ports if p not in result]
    for port, up in zip(todo, _pool.map(_up, todo)):
        result[port] = up
        with _status_lock:
            _status[port] = (time.monotonic(), up)
    return result
