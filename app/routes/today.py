"""The Overview page (its other parts are the apps' own addresses)."""
import urllib.error
from xml.etree import ElementTree

from web.router import get

from features.mail import MailError
from features.today import PARTS, today


@get("/api/today/")
def part(req):
    """/api/today/mail, /birthdays or /people; tz= the page's time zone."""
    if req.rest not in PARTS:
        return req.send_json(404, {"error": "there's no such part"})
    try:
        return req.send_json(200, today(req.rest, req.arg("tz")[:64]))
    except LookupError:
        return req.send_json(409, {"error": "that app isn't set up"})
    except (MailError, urllib.error.URLError, OSError, ValueError, ElementTree.ParseError):
        return req.send_json(502, {"error": "it didn't answer"})
