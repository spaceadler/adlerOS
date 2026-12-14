"""Whether an app can open in a window: its headers asked for first, to
honour one that forbids being framed (and a stock CryptPad, which can't
run framed), and whether its certificate is one a browser trusts."""
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from core.settings import local_address



_frames = {}
_frames_lock = threading.Lock()
FRAME_TTL = 600


def frame_headers(app):
    """The headers of the app's page, as the browser will get them: from its
    address when that's a name of its own (through your reverse proxy, which
    can add headers), else at its port on this machine (no DNS needed). None
    if it doesn't answer."""
    host = urllib.parse.urlsplit(app["url"]).hostname or ""
    here = local_address()
    own_name = host not in ("127.0.0.1", "localhost", here)
    urls = [app["url"]] if own_name or not app.get("port") else []
    if app.get("port"):
        urls += [f"http://{here}:{app['port']}/", f"https://{here}:{app['port']}/"]
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # only to read its headers: its own certificate, often
    for url in urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "adlerOS"})
            with urllib.request.urlopen(request, timeout=4, context=context) as response:
                return response.headers
        except urllib.error.HTTPError as e:
            return e.headers  # a 401 or 404 page says it as well as any
        except (OSError, ValueError):
            continue
    return None


def cert_trusted(url):
    """Whether an https address has a certificate browsers accept. Not
    answering at all isn't a no: frame_headers says that."""
    try:
        request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "adlerOS"})
        with urllib.request.urlopen(request, timeout=4, context=ssl.create_default_context()):
            return True
    except urllib.error.HTTPError:
        return True  # it answered, over a trusted connection
    except urllib.error.URLError as e:
        return not isinstance(e.reason, ssl.SSLCertVerificationError)
    except (OSError, ValueError):
        return True


def frame_allowed(headers, host, secure=False):
    """Whether these headers let a page at `host` (adlerOS, on HTTPS if
    secure) show it in a frame. As browsers decide it: a CSP frame-ancestors,
    when there is one, is what counts, and X-Frame-Options beside it is
    ignored (Vaultwarden sends both, SAMEORIGIN and the
    ALLOWED_IFRAME_ANCESTORS you gave it). A scheme alone counts too: https:
    is any page on HTTPS (CryptPad's, with embedding on), http: any at all."""
    policy = " ".join(headers.get_all("Content-Security-Policy") or [])
    match = re.search(r"frame-ancestors\s+([^;]*)", policy, re.I)
    if not match:
        # DENY, SAMEORIGIN (adlerOS is another origin), ALLOW-FROM (obsolete)
        return not headers.get("X-Frame-Options", "").strip()
    name = host.split(":")[0].lower()
    for source in match[1].lower().split():
        bare = re.sub(r"^[a-z][a-z0-9+.-]*://", "", source).rstrip("/")
        if source == "*" or bare in (host.lower(), name) or (bare.startswith("*.") and name.endswith(bare[1:])):
            return True
        if source == "http:" or (source == "https:" and secure):  # http: takes HTTPS pages too (CSP 3)
            return True
    return False


# Apps whose own pages refuse to run inside another page, whatever their
# headers allow: CryptPad, with embedding on, still stops its drive, its
# office apps and its home page in a frame, so a window would only show its
# error or "Loading…" for good. Unless it's been patched to (the homelab's
# cryptpad/embed-patch.sh marks what it changes "adleros-embed"): then its
# headers decide, as for any app. app: (a file of its pages, the marker,
# why not). A registry entry's "window": "frame" says so by hand.
FRAME_REFUSED = {"cryptpad": ("/common/sframe-common-outer.js", "adleros-embed",
                              "its own pages refuse to run inside another page")}


def frame_patched(app, path, marker):
    """Whether the app serves that file with the marker in it: at its
    address, else at its port on this machine."""
    urls = [urllib.parse.urljoin(app["url"], path)]
    if app.get("port"):
        urls.append(f"http://{local_address()}:{app['port']}{path}")
    for url in urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "adlerOS"})
            with urllib.request.urlopen(request, timeout=6) as r:
                return marker.encode() in r.read(2 * 1024 * 1024)
        except (OSError, ValueError):
            continue
    return False


def frame_answer(app, host, secure):
    """{"frame": bool, "why": ...}: whether the app can open in a window."""
    url = app.get("url") or ""
    if not url:
        return {"frame": False, "why": "it has no web page"}
    if app.get("window") == "tab":
        return {"frame": False, "why": "it works best in a tab of its own"}
    refusal = FRAME_REFUSED.get(app.get("known") or app["id"])
    if app.get("window") == "https" and not secure:
        return {"frame": False, "why": "in a window it needs adlerOS on HTTPS too"}
    if secure and url.startswith("http:"):
        return {"frame": False, "why": "its page is plain HTTP and adlerOS is on HTTPS"}
    key = (app["id"], url, host)
    with _frames_lock:
        cached = _frames.get(key)
    if cached and time.monotonic() - cached[0] < FRAME_TTL:
        return cached[1]
    headers = frame_headers(app)
    if headers is None:
        answer = {"frame": False, "why": "it didn't answer adlerOS's check"}
    elif refusal and app.get("window") != "frame" and not frame_patched(app, refusal[0], refusal[1]):
        answer = {"frame": False, "why": refusal[2]}
    elif url.startswith("https:") and not cert_trusted(url):
        # A browser shows nothing at all in a frame whose certificate it
        # doesn't trust (no warning to click through): a blank window.
        answer = {"frame": False, "why": "its certificate isn't one browsers trust (its own, made for itself)"}
    elif frame_allowed(headers, host, secure):
        answer = {"frame": True, "why": ""}
    else:
        answer = {"frame": False, "why": "it doesn't allow being shown inside another page"}
    with _frames_lock:
        _frames[key] = (time.monotonic(), answer)
    return answer
