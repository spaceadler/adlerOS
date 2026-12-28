"""The page's scripts and styles, joined and compressed for the browser.

index.html names every script and stylesheet by itself, and that's how they're
written. Sent like that, one visit is 100 requests. So the page goes out with
the scripts as one file and the styles as another, in index.html's order:

    /static/joined/<hash>.js|css    everything joined, gzipped
    /static/~<hash>/fonts/...       any other static file

Both hashes are of what's inside, so the browser keeps them for good and never
asks about them again. A change to a file gives a new address, on the next
load of the page: every load looks at the files' times, nothing needs a
restart or a build.

A joined file that breaks (one bad script stops them all) sends the browser to
/?separate=1, where the files come one by one and the console names the bad
one: static/home/joined.js. ADLEROS_BUNDLE=off does that for everyone.
"""
import gzip
import hashlib
import re
import sys
import threading

from core.config import BUNDLE, ICON_OVERRIDES, STATIC

FOREVER = "public, max-age=31536000, immutable"
KEPT = 12  # joined files remembered: a page opened just before a change still gets its own
CHECK = "home/joined.js"  # stays by itself: it looks whether the rest ran
SCRIPT = re.compile(r'[ \t]*<script src="/static/([\w./-]+\.js)" defer></script>\n')
STYLE = re.compile(r'[ \t]*<link rel="stylesheet" href="/static/([\w./-]+\.css)">\n')
# Addresses that get the hash of the static files put in, in the page and in what's joined.
ASSET = re.compile(r"/(?:static|api/dock-icon)/(?!joined/)")
CSS_ASIDE = re.compile(r'/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S)


class Answer:
    """Something to send, gzipped, with its hash."""

    def __init__(self, text):
        self.packed = gzip.compress(text.encode(), 9, mtime=0)
        self.hash = digest(text.encode())

    @property
    def plain(self):  # for the rare client that doesn't take gzip
        return gzip.decompress(self.packed)


def digest(data):
    return hashlib.sha256(data).hexdigest()[:16]


_lock = threading.Lock()
_seen = None  # the files' names, times and sizes when _page was made
_page = None
_assets = ""  # the hash of every static file that isn't joined
_joined = {}  # "<hash>.js" -> Answer, oldest first
_packed = {}  # path -> (etag, gzipped)


def _files():
    """Every file the page is made of: [(path, time, size)]."""
    found = []
    for folder in (STATIC, ICON_OVERRIDES):
        for path in sorted(folder.rglob("*")) if folder.is_dir() else ():
            try:
                stat = path.stat()
            except OSError:
                continue
            if path.is_file():
                found.append((path, stat.st_mtime_ns, stat.st_size))
    return found


def _hash_assets(files):
    whole = hashlib.sha256()
    for path, _, _ in files:
        own = path.is_relative_to(STATIC) and "vendor" not in path.parts
        if own and path.suffix in (".js", ".css", ".html") and path.name != "joined.js":
            continue
        try:
            whole.update(f"{path}\0{digest(path.read_bytes())}\0".encode())
        except OSError:
            continue
    return whole.hexdigest()[:16]


def _read(name):
    try:
        return (STATIC / name).read_text()
    except (OSError, UnicodeDecodeError) as e:
        print(f"joined: {name} left out: {e}", file=sys.stderr, flush=True)
        return ""


def _join_scripts(names):
    # A ; between files: one ending without it would run into the next.
    # The last line tells static/home/joined.js that all of it ran.
    parts = [f"/* ======== {name} ======== */\n{_read(name)}\n;\n" for name in names]
    return '"use strict";\n' + "".join(parts) + 'document.documentElement.dataset.joined = "all";\n'


def _join_styles(names):
    parts = []
    for name in names:
        css = _read(name)
        # On its own, a file's end closes what it left open. Here it wouldn't.
        bare = CSS_ASIDE.sub("", css)
        css += "\n*/" if "/*" in bare else ""
        css += "\n}" * max(0, bare.count("{") - bare.count("}"))
        parts.append(f"/* ======== {name} ======== */\n{css}\n")
    return "".join(parts)


def _hashed(text):
    return ASSET.sub(lambda m: f"{m[0]}~{_assets}/", text)


def _keep(text, suffix):
    answer = Answer(_hashed(text))
    name = f"{answer.hash}{suffix}"
    _joined.pop(name, None)
    _joined[name] = answer
    while len(_joined) > KEPT:
        del _joined[next(iter(_joined))]
    return f"/static/joined/{name}"


def _swap(html, tag, line):
    """The page with its first `tag` line replaced by `line`, the others gone."""
    first = tag.search(html)
    return tag.sub("", html[:first.start()]) + line + tag.sub("", html[first.start():]) if first else html


def _build(files):
    global _assets
    _assets = _hash_assets(files)
    html = (STATIC / "index.html").read_text()
    scripts = [name for name in SCRIPT.findall(html) if name != CHECK]
    styles, script = _keep(_join_styles(STYLE.findall(html)), ".css"), _keep(_join_scripts(scripts), ".js")
    html = _swap(html, STYLE, f'  <link rel="stylesheet" href="{styles}">\n')
    html = _swap(html, SCRIPT, "".join(f'  <script src="{src}" defer></script>\n' for src in (script, f"/static/{CHECK}")))
    return Answer(_hashed(html))


def page():
    """index.html with everything joined, or None when that's switched off."""
    global _seen, _page
    if not BUNDLE:
        return None
    files = _files()
    with _lock:
        if files != _seen:
            _page = _build(files)
            _seen = files
        return _page


def joined(name):
    return _joined.get(name)


def unhash(rest):
    """An address after /static/ without its ~<hash>/, and whether the browser
    may keep what's there for good (the hash is today's)."""
    if not rest.startswith("~"):
        return rest, False
    version, _, name = rest[1:].partition("/")
    return name, version == _assets


def packed(path, etag):
    """A static file gzipped, once for as long as it stays the same."""
    kept = _packed.get(path)
    if not kept or kept[0] != etag:
        kept = _packed[path] = (etag, gzip.compress(path.read_bytes(), 9, mtime=0))
    return kept[1]
