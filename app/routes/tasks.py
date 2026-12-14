"""Tasks: your to-dos from Vikunja (Today, Upcoming, projects as lists or
boards, labels), or kept here until Vikunja is connected; and every change
to them."""
import json
import urllib.error

from web.router import get, post
from web.upstream import Upstream, asks

from features.tasks import tasks_read, tasks_status, tasks_write

VIKUNJA = Upstream("Vikunja", "vikunja", "Tasks isn't connected to Vikunja", passed_on=(), missing=True)


@get("/api/tasks/status")
@asks(VIKUNJA)
def status(req):
    return req.send_json(200, tasks_status())


@get("/api/tasks/")
@asks(VIKUNJA)
def tasks(req):
    """/api/tasks/today, upcoming, projects, labels, list, board…"""
    return req.send_json(200, tasks_read(req.rest, req.query))


@post("/api/tasks/change")
def change(req):
    try:
        return req.send_json(200, tasks_write(req.body))
    except KeyError as e:
        return req.send_json(404, {"error": str(e).strip("'")})
    except LookupError:
        return req.send_json(409, {"error": "Tasks isn't connected to Vikunja"})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)})
    except urllib.error.HTTPError as e:
        try:
            said = json.loads(e.read()).get("message")
        except (ValueError, AttributeError, OSError):
            said = None
        return req.send_json(502, {"error": f"Vikunja said {e.code}{f': {said}' if said else ''}", "vikunja": e.code})
    except OSError as e:
        return req.send_json(502, {"error": f"can't reach Vikunja ({e})"})
