"""Looking back on a day, a week or a year."""
import sqlite3
import urllib.error
from xml.etree import ElementTree

from web.router import get

from features.metrics import Off
from features.lookback import PARTS, lookback
from features.year import PARTS as YEAR_PARTS, year
from features.years import PARTS as GROWN, SPANS, grown, years


def asked(req, find):
    """What a part found, or why it couldn't look."""
    try:
        return req.send_json(200, find())
    except Off as e:
        return req.send_json(409, {"error": str(e)})
    except LookupError:
        return req.send_json(409, {"error": "that app isn't set up"})
    except (urllib.error.URLError, OSError, sqlite3.Error, ElementTree.ParseError):
        return req.send_json(502, {"error": "it didn't answer"})
    except (ValueError, KeyError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/lookback")
def part(req):
    """?part=events|tasks|photos|places|heard|tv|memos|calculator|home|mood|code|calls|people|trips|videos|time&from=&to=&tz=: the days' own."""
    if req.arg("part") not in PARTS:
        return req.send_json(404, {"error": "there's no such part"})
    return asked(req, lambda: lookback(req.arg("part"), req.arg("from"), req.arg("to"), req.arg("tz")[:64]))


@get("/api/year")
def a_year(req):
    """?part=time|music|heard|photos|places|events|tasks|journal|notes|videos|books|news|mail|documents|tv|memos|calculator|home|mood|trips|calls|people&year=&tz=: {found}, null when there's nothing."""
    if req.arg("part") not in YEAR_PARTS:
        return req.send_json(404, {"error": "there's no such part"})
    return asked(req, lambda: year(req.arg("part"), int(req.arg("year")), req.arg("tz")[:64]))


@get("/api/years")
def the_years(req):
    """?tz=: the years before this one your apps may have something from."""
    return asked(req, lambda: years(req.arg("tz")[:64]))


@get("/api/years/grown")
def how_it_grew(req):
    """?part=photos|music|words|places|finished|events|commits|mood|people|calls|trips|… (features/years.py)&day=&span=month|season|year&tz=: that much in the same days of each year."""
    if req.arg("part") not in GROWN or req.arg("span") not in SPANS:
        return req.send_json(404, {"error": "there's no such part"})
    return asked(req, lambda: grown(req.arg("part"), req.arg("day"), req.arg("span"), req.arg("tz")[:64]))
