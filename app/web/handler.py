"""One request: who's asking, whether they may, and the route that answers.

    request arrives -> on ADLEROS_NETWORKS? (else no answer at all)
                    -> find its route (web/router.py)
                    -> a change from another site? logged in? its JSON
                       body read; admin mode? storage mounted?
                    -> the route's function answers, with the helpers below
"""
import base64
import gzip
import hashlib
import ipaddress
import json
import re
import shutil
import sys
import urllib.parse
import zipfile
from email.message import Message
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler

from core.auth import admin_on, session_id
from core.config import COOKIE, PAGE_CSP, PDF_WORKER_CSP, STATIC, STATIC_TYPES
from features.files import INLINE_TYPES, ZIP_SQUEEZED, places_on, zip_members
from features.terminal import WebSocket
from web import joined, router
from web.network import ALLOWED_NETWORKS, TRUSTED_PROXIES, note_refused

# What a file passed on from elsewhere may do when opened: nothing.
SANDBOX = "default-src 'none'; sandbox"
SILENCE = 30  # seconds a request's headers, or its JSON, may stop coming before it's given up on


class Request(BaseHTTPRequestHandler):
    server_version = "homelab"
    sys_version = ""
    login_id = ""  # this request's login, once logged_in() has looked
    timeout = SILENCE  # until the headers are in (parse_request)
    headers = Message()  # none yet: a connection that times out before them is still logged

    # ------------------------------------------------------------ answering

    def do_GET(self):
        self.dispatch("GET")

    def do_HEAD(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def do_PUT(self):
        self.dispatch("PUT")

    def dispatch(self, method):
        url = urllib.parse.urlsplit(self.path)
        self.query = urllib.parse.parse_qs(url.query)
        route, self.rest = router.find(method, url.path)
        self.body = None
        if method != "GET" and self.cross_site():
            return self.send_json(403, {"error": "only adlerOS's own page can do that"})
        if not route:
            if url.path.startswith("/api/") and method != "PUT" and not self.logged_in():
                return self.send_json(401, {"error": "login required"})
            return self.send(404, b"not found")
        if not route.public and not self.logged_in():
            return self.send_json(401, {"error": "login required"})
        if method == "POST" and route.body:
            self.body = self.read_json(route.body)
            if self.body is None:
                return self.send_json(400, {"error": "expected a JSON object"})
        if route.admin and not self.admin():
            return self.send_json(403, {"error": "admin mode is off", "admin": True})
        if route.storage and not places_on():
            return self.send_json(404, {"error": "no storage folder is mounted"})
        return route.answer(self)

    def arg(self, name, default=""):
        """A query parameter's first value."""
        return self.query.get(name, [default])[0]

    # ------------------------------------------------------- who's asking

    # Through a reverse proxy we trust, it passes the real client and scheme
    # along; anything else is talking to us directly, and its headers count
    # for nothing (they'd let anyone dodge the login lockout).
    def _from_proxy(self):
        try:
            peer = ipaddress.ip_address(self.client_address[0])
        except ValueError:
            return False
        return any(peer in network for network in TRUSTED_PROXIES)

    def _visitor(self):
        """Who's asking: the address the proxy names, in X-Real-IP or as the
        last of X-Forwarded-For (the one it added itself). A proxy that sets
        only one of them passes on what the visitor wrote in the other, so
        two that differ are no answer: None."""
        if not self._from_proxy():
            return self.client_address[0]
        said = self.headers.get_all("X-Real-IP", [])
        passed = ",".join(self.headers.get_all("X-Forwarded-For", []))
        if passed:
            said = [*said, passed.rsplit(",", 1)[-1]]
        try:
            named = {ipaddress.ip_address(a.strip()) for a in said}
        except ValueError:
            return None
        named = {str(getattr(a, "ipv4_mapped", None) or a) for a in named}
        if len(named) > 1:
            return None
        return named.pop() if named else self.client_address[0]

    def client(self):
        return self._visitor() or self.client_address[0]

    def https(self):
        return self._from_proxy() and self.headers.get("X-Forwarded-Proto") == "https"

    def allowed(self):
        if ALLOWED_NETWORKS is None:
            return True
        try:
            who = ipaddress.ip_address(self._visitor() or "")
        except ValueError:
            return False
        who = getattr(who, "ipv4_mapped", None) or who
        return any(who in network for network in ALLOWED_NETWORKS)

    # Not one of ADLEROS_NETWORKS: no answer at all, not even the lock screen.
    def parse_request(self):
        if not super().parse_request():
            return False
        self.connection.settimeout(None)  # an upload, a paused film or a terminal may be quiet for long
        if self.allowed():
            return True
        note_refused(self.client(), self._from_proxy())
        self.close_connection = True
        return False

    # SameSite cookies don't stop your other apps: every port of this machine,
    # and every name under your domain, is the same "site" to a browser. So a
    # change has to come from adlerOS's own page, which the browser vouches for.
    def cross_site(self):
        site = self.headers.get("Sec-Fetch-Site")
        if site is not None:
            return site not in ("same-origin", "none")
        origin = self.headers.get("Origin")
        if not origin:
            return False  # not a browser (curl, a script), or one too old to say
        return urllib.parse.urlsplit(origin).netloc != self.headers.get("Host", "")

    def session_token(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        morsel = cookie.get(COOKIE)
        return morsel.value if morsel else None

    def logged_in(self):
        """Whether this request comes with a live login; it keeps that login
        going. Every route past the public ones asks this first, so login_id
        is this request's from then on."""
        self.login_id = session_id(self.session_token(), touch=True)
        return bool(self.login_id)

    def admin(self):
        """Whether this request's login has admin mode on."""
        return admin_on(self.login_id)

    def cookie_header(self, value, max_age=None):
        """The login cookie. Without max_age it's the browser session's, gone
        when the browser closes, so no login is kept from one visit to the
        next."""
        secure = "; Secure" if self.https() else ""
        age = f"; Max-Age={max_age}" if max_age is not None else ""
        return ("Set-Cookie",
                f"{COOKIE}={value}; Path=/{age}; HttpOnly; SameSite=Strict{secure}")

    # ------------------------------------------------------------ reading

    def read_json(self, limit=4096):
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return None
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if not 0 < length <= limit:
            return None
        self.connection.settimeout(SILENCE)
        try:
            body = json.loads(self.rfile.read(length))
        except (TimeoutError, ValueError):
            return None
        finally:
            self.connection.settimeout(None)
        return body if isinstance(body, dict) else None

    def length(self):
        """The body's length (Content-Length), or -1 when it doesn't say."""
        try:
            return int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            return -1

    # ------------------------------------------------------------ sending

    def send(self, status, body=b"", ctype="text/plain; charset=utf-8", headers=(), csp=PAGE_CSP, framed="DENY"):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", framed)
        self.send_header("Referrer-Policy", "no-referrer")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, status, obj, headers=()):
        body = json.dumps(obj).encode()
        self.send(status, body, "application/json", [("Cache-Control", "no-store"), *headers])

    def send_gzipped(self, body, level=6):
        """A big JSON answer (Music's library), gzipped when the browser takes that."""
        headers = [("Cache-Control", "no-store"), ("Vary", "Accept-Encoding")]
        if self.takes_gzip():
            body = gzip.compress(body, level)
            headers.append(("Content-Encoding", "gzip"))
        return self.send(200, body, "application/json", headers)

    def send_kept(self, answer, ctype, cache, etag):
        """Something already gzipped in memory (web/joined.py), or a 304 when
        the browser has it."""
        headers = [("Cache-Control", cache), ("ETag", etag), ("Vary", "Accept-Encoding")]
        if self.headers.get("If-None-Match") == etag:
            return self.send_unchanged(headers)
        body = answer.packed if self.takes_gzip() else answer.plain
        if self.takes_gzip():
            headers.append(("Content-Encoding", "gzip"))
        self.send(200, body, ctype, headers)

    def send_unchanged(self, headers):
        self.send_response(304)
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()

    def takes_gzip(self):
        return "gzip" in self.headers.get("Accept-Encoding", "")

    def serve_page(self):
        """The page, its scripts and styles joined, unless that's switched off
        (ADLEROS_BUNDLE) or this visit asks for them one by one."""
        page = None if self.arg("separate") else joined.page()
        if not page:
            return self.serve_static("index.html")
        self.send_kept(page, STATIC_TYPES[".html"], "no-cache", f'"{page.hash}"')

    def serve_static(self, name):
        if name.startswith("joined/"):
            answer = joined.joined(name.removeprefix("joined/"))
            if not answer:
                return self.send(404, b"not found")
            return self.send_kept(answer, STATIC_TYPES[name[name.rindex("."):]], joined.FOREVER, f'"{answer.hash}"')
        name, forever = joined.unhash(name)
        parts = name.split("/")
        path = STATIC.joinpath(*parts)
        if (len(parts) > 2 or any(not p or p.startswith(".") for p in parts)
                or not path.is_file() or path.suffix not in STATIC_TYPES):
            return self.send(404, b"not found")
        self.serve_file(path, joined.FOREVER if forever else "no-cache",
                        PDF_WORKER_CSP if name == "vendor/pdfjs-worker.js" else PAGE_CSP, squeeze=forever)

    def serve_file(self, path, cache="no-cache", csp=PAGE_CSP, squeeze=False):
        """A file with an ETag, so revalidating unchanged files costs a 304.
        squeeze: gzipped, when it's text and worth it."""
        stat = path.stat()
        etag = f'"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
        headers = [("Cache-Control", cache), ("ETag", etag)]
        if self.headers.get("If-None-Match") == etag:
            return self.send_unchanged(headers)
        ctype = STATIC_TYPES.get(path.suffix.lower(), "application/octet-stream")
        squeeze = squeeze and stat.st_size > 1024 and path.suffix in (".js", ".json", ".svg", ".wasm", ".ttf")
        if squeeze:
            headers.append(("Vary", "Accept-Encoding"))
        if squeeze and self.takes_gzip():
            headers.append(("Content-Encoding", "gzip"))
            return self.send(200, joined.packed(path, etag), ctype, headers, csp=csp)
        self.send(200, path.read_bytes(), ctype, headers, csp=csp)

    def pass_on(self, upstream, ctype, status=200, copy=("Content-Length",), disposition="inline",
                cache="private, no-cache", csp=SANDBOX):
        """Another app's answer (Immich's, Paperless', Jellyfin's…), passed
        on as it comes: its type, the headers named in copy, nothing that
        can run."""
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        for name in copy:
            if upstream.headers.get(name):
                self.send_header(name, upstream.headers[name])
        self.send_header("Content-Disposition", disposition)
        self.send_header("Content-Security-Policy", csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", cache)
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            while chunk := upstream.read(256 * 1024):
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the page stopped it (a video sought elsewhere)

    def send_file_stream(self, real, inline, cache="private, no-cache"):
        """A file, streamed; Range requests (seeking in a video) work. Inline
        only for types that can't run code."""
        size = real.stat().st_size
        ctype = INLINE_TYPES.get(real.suffix.lower()) if inline else None
        start, end = 0, size - 1
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if match and size:
            a, b = match.groups()
            start = int(a) if a else max(0, size - int(b or 0))
            end = min(size - 1, int(b)) if a and b else size - 1
            if start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
        self.send_response(206 if match and size else 200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(max(0, end - start + 1)))
        self.send_header("Accept-Ranges", "bytes")
        if match and size:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        quoted = urllib.parse.quote(real.name)
        self.send_header("Content-Disposition", f"{'inline' if ctype else 'attachment'}; filename*=UTF-8''{quoted}")
        # PDFs keep the browser's viewer; everything else can't run anything.
        self.send_header("Content-Security-Policy", "default-src 'none'" if real.suffix.lower() == ".pdf" else "default-src 'none'; img-src 'self'; media-src 'self'; sandbox")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", cache)
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(real, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1024 * 1024, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def send_zip(self, place, folder):
        """A folder and everything in it as one .zip (Download as zip), packed
        as it's sent: nothing is written here first, so a big folder starts
        downloading at once. Its length isn't known, so the connection closes
        at the end. Whatever can't be read is named in a note inside."""
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        quoted = urllib.parse.quote(f"{folder.name}.zip")
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quoted}")
        self.send_header("Content-Security-Policy", SANDBOX)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        if self.command == "HEAD":
            return
        unread = []
        try:
            with zipfile.ZipFile(self.wfile, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as zf:
                for arc, real in zip_members(place, folder):
                    try:
                        info = zipfile.ZipInfo.from_file(real, arc, strict_timestamps=False)
                        if info.is_dir():
                            zf.writestr(info, b"")
                            continue
                        info.compress_type = zipfile.ZIP_DEFLATED
                        info._compresslevel = 1 if real.suffix.lower() in ZIP_SQUEEZED else 6
                        with open(real, "rb") as src, zf.open(info, "w") as dest:
                            shutil.copyfileobj(src, dest, 1024 * 1024)
                    except ConnectionError:
                        raise  # the browser stopped the download
                    except OSError as e:
                        unread.append(f"{arc}: {e.strerror or e}")
                if unread:
                    zf.writestr(f"{folder.name}/(adlerOS) couldn't read these.txt",
                                "These couldn't be read, so they aren't in this zip:\n\n" + "\n".join(unread) + "\n")
        except OSError:
            return  # the browser went away mid-download

    def websocket(self):
        """This request's connection as a WebSocket (RFC 6455's handshake),
        or None once an error has been sent."""
        key = self.headers.get("Sec-WebSocket-Key", "")
        try:
            good_key = len(base64.b64decode(key, validate=True)) == 16
        except ValueError:
            good_key = False
        if (self.headers.get("Upgrade", "").lower() != "websocket" or "upgrade" not in self.headers.get("Connection", "").lower()
                or self.headers.get("Sec-WebSocket-Version") != "13" or not good_key):
            self.send_json(400, {"error": "expected a WebSocket"})
            return None
        accept = base64.b64encode(hashlib.sha1(key.encode() + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest()).decode()
        self.protocol_version = "HTTP/1.1"  # browsers want a 1.1 status line for this one
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        self.end_headers()
        self.close_connection = True  # after it, nothing else on this connection
        return WebSocket(self.rfile, self.connection)

    def log_message(self, fmt, *args):
        # A share link's token is all it takes to get its file: not in the log.
        line = re.sub(r"/s/[^\s?\"']+", "/s/(token)", fmt % args)
        sys.stderr.write(f"{self.client()} {line}\n")
