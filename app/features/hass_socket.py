"""Home Assistant's websocket, as much of it as Home needs: rooms, devices'
names, what it found on the network and its words for things have no other
address. One connection for a few questions, then it's closed."""
import base64
import contextlib
import hashlib
import json
import os
import socket
import ssl
import struct
import urllib.parse

from features.hass import ANSWER_MAX, hass

MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"  # RFC 6455's


class Refused(ValueError):
    """Home Assistant's own reason for not doing it."""


class Socket:
    def __init__(self, url, token, timeout=25):
        at = urllib.parse.urlsplit(url)
        port = at.port or (443 if at.scheme == "https" else 80)
        self.sock = socket.create_connection((at.hostname, port), timeout=timeout)
        try:
            if at.scheme == "https":
                self.sock = ssl.create_default_context().wrap_socket(self.sock, server_hostname=at.hostname)
            self.file = self.sock.makefile("rb")
            key = base64.b64encode(os.urandom(16)).decode()
            self.sock.sendall((f"GET {at.path.rstrip('/')}/api/websocket HTTP/1.1\r\nHost: {at.netloc}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
            if b" 101 " not in self.file.readline(1024):
                raise OSError("no websocket there")
            took = False
            while (line := self.file.readline(8192)) not in (b"\r\n", b""):
                name, _, value = line.decode("latin-1").partition(":")
                took |= name.lower() == "sec-websocket-accept" and value.strip() == base64.b64encode(hashlib.sha1((key + MAGIC).encode()).digest()).decode()
            if not took:
                raise OSError("not a websocket's answer")
            self.last = 0
            self.hear()  # auth_required
            self.say({"type": "auth", "access_token": token})
            if self.hear().get("type") != "auth_ok":
                raise PermissionError("token refused")
        except BaseException:
            self.close()
            raise

    def close(self):
        with contextlib.suppress(OSError):
            self.sock.close()

    def frame(self, kind, data):
        mask = os.urandom(4)
        size = len(data)
        head = bytes([0x80 | kind]) + (bytes([0x80 | size]) if size < 126 else b"\xfe" + struct.pack(">H", size) if size < 65536 else b"\xff" + struct.pack(">Q", size))
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def say(self, message):
        self.frame(1, json.dumps(message).encode())

    def read(self, n):
        data = self.file.read(n)
        if len(data) != n:
            raise OSError("Home Assistant hung up")
        return data

    def hear(self):
        whole = b""
        while True:
            first, second = self.read(2)
            size = second & 0x7F
            if size > 125:
                size = struct.unpack(">H" if size == 126 else ">Q", self.read(2 if size == 126 else 8))[0]
            if size + len(whole) > ANSWER_MAX:
                raise OSError("too long an answer")
            data = self.read(size)
            kind = first & 15
            if kind == 8:
                raise OSError("Home Assistant hung up")
            if kind == 9:
                self.frame(10, data)
            elif kind in (0, 1):
                whole += data
                if first & 0x80:
                    return json.loads(whole)

    def ask(self, kind, **more):
        self.last += 1
        self.say({"id": self.last, "type": kind, **more})
        while True:
            got = self.hear()
            if got.get("id") == self.last and got.get("type") == "result":
                if not got.get("success"):
                    raise Refused(str((got.get("error") or {}).get("message") or "Home Assistant said no")[:300])
                return got.get("result")


@contextlib.contextmanager
def talking():
    """ask(kind, …) for as long as the `with` lasts."""
    url, token = hass()
    if not url or not token:
        raise LookupError("not set up")
    s = Socket(url, token)
    try:
        yield s.ask
    finally:
        s.close()
