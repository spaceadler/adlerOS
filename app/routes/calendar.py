"""Calendar: your CalDAV server's calendars and events, and an event made,
moved or changed there (this one, this and the ones after, or all)."""
import datetime
import urllib.error
from xml.etree import ElementTree

from web.router import get, post
from web.upstream import Upstream, asks

import ical

from features.calendar import calendar_events, calendar_status, calendar_write

CALDAV = Upstream("the calendar server", "caldav", "Calendar isn't set up", status=lambda: calendar_status(),
                  passed_on=(), unreachable=(OSError, ElementTree.ParseError))


@get("/api/calendar/status")
@asks(CALDAV)
def status(req):
    return req.send_json(200, calendar_status())


@get("/api/calendar/events")
@asks(CALDAV)
def events(req):
    return req.send_json(200, calendar_events(req.query))


@post("/api/calendar/event")
def event(req):
    viewer = ical.named_zone(str(req.body.get("tz") or "")[:64]) or datetime.timezone.utc
    try:
        return req.send_json(200, calendar_write(req.body, viewer))
    except LookupError as e:
        return req.send_json(409, {"error": "Calendar isn't set up" if str(e) == "not set up" else str(e)})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except urllib.error.HTTPError as e:
        if e.code == 412:
            return req.send_json(409, {"error": "It changed somewhere else meanwhile: it's shown as it is now; make your change again.", "conflict": True})
        if e.code in (401, 403):
            return req.send_json(403, {"error": "The calendar server didn't let it be changed (a calendar you may only read?)."})
        return req.send_json(502, {"error": f"the calendar server said {e.code}"})
    except (OSError, ElementTree.ParseError) as e:
        return req.send_json(502, {"error": f"can't reach the calendar server ({e})"})
