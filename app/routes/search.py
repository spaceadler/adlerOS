"""Search's answers from inside your apps (names of files: routes/files.py)."""
import urllib.error
from xml.etree import ElementTree

from web.router import get

from features.inside import INSIDE, inside
from features.mail import MailError


@get("/api/search/inside", storage=True)
def search(req):
    """?in= one of INSIDE, q= the words, tz= the page's time zone."""
    where = req.arg("in")
    if where not in INSIDE:
        return req.send_json(404, {"error": "there's no such place to search"})
    try:
        return req.send_json(200, {"items": inside(where, req.arg("q")[:200], req.arg("tz")[:64])})
    except (MailError, urllib.error.URLError, OSError, ValueError, ElementTree.ParseError):
        return req.send_json(502, {"error": "it didn't answer"})
