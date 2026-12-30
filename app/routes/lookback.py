"""Looking back on a day or a week, and Dawarich, where the places come from."""
import sqlite3
import urllib.error
from xml.etree import ElementTree

from web.router import get, post

from features.dawarich import dawarich_connect, dawarich_status
from features.lookback import PARTS, lookback
from features.year import PARTS as YEAR_PARTS, year


def asked(req, find):
    """What a part found, or why it couldn't look."""
    try:
        return req.send_json(200, find())
    except LookupError:
        return req.send_json(409, {"error": "that app isn't set up"})
    except (urllib.error.URLError, OSError, sqlite3.Error, ElementTree.ParseError):
        return req.send_json(502, {"error": "it didn't answer"})
    except (ValueError, KeyError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/lookback")
def part(req):
    """?part=events|tasks|photos|places|heard|time&from=&to=&tz=: the days' own."""
    if req.arg("part") not in PARTS:
        return req.send_json(404, {"error": "there's no such part"})
    return asked(req, lambda: lookback(req.arg("part"), req.arg("from"), req.arg("to"), req.arg("tz")[:64]))


@get("/api/year")
def a_year(req):
    """?part=time|music|heard|photos|places|events|tasks|journal|notes|videos|books|news|mail|documents&year=&tz=: {found}, null when there's nothing."""
    if req.arg("part") not in YEAR_PARTS:
        return req.send_json(404, {"error": "there's no such part"})
    return asked(req, lambda: year(req.arg("part"), int(req.arg("year")), req.arg("tz")[:64]))


@get("/api/places/status")
def status(req):
    return req.send_json(200, dawarich_status())


@post("/api/places/connect")
def connect(req):
    """{key}: Dawarich's API key, kept once it works; an empty one disconnects."""
    try:
        return req.send_json(200, dawarich_connect(str(req.body.get("key") or "").strip()))
    except LookupError:
        return req.send_json(409, {"error": "Dawarich isn't installed here. Give its address as DAWARICH_URL in the settings file if it runs elsewhere."})
    except urllib.error.HTTPError as e:
        return req.send_json(400 if e.code in (401, 403) else 502, {"error": "Dawarich refused that key." if e.code in (401, 403) else f"Dawarich said {e.code}."})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except OSError:
        return req.send_json(502, {"error": "Dawarich didn't answer. Is it running?"})
