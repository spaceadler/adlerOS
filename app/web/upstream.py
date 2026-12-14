"""Routes that ask another app (Immich, Paperless, Vikunja, a CalDAV
server): what goes wrong there, said the same way every time.

    @get("/api/gallery/albums")
    @asks(IMMICH)
    def albums(req): ...

The feature raises LookupError when it isn't set up, ValueError for a bad
question; the app's own errors (HTTPError) and an unreachable app (OSError)
become the answers below.
"""
import functools
import urllib.error
from dataclasses import dataclass, replace
from typing import Callable, Optional


@dataclass(frozen=True)
class Upstream:
    name: str                      # "Immich": "Immich said 404", "can't reach Immich (…)"
    key: str                       # the page's key for the app's code: {"immich": 404}
    unset: str                     # LookupError's answer: "Gallery isn't set up"
    status: Optional[Callable] = None  # the window's status, sent with `unset`
    passed_on: tuple = (400, 401, 403, 404)  # the app's codes the page gets as they are (else 502)
    unreachable: tuple = (OSError,)  # errors that mean "can't reach it"
    bad: tuple = (ValueError,)     # errors that mean a bad question (400)
    missing: bool = False          # KeyError: no such thing (404), not "isn't set up"


def asks(app, **changes):
    """A route that asks `app`; changes: this route's own differences
    (asks(IMMICH, passed_on=(400,)))."""
    if changes:
        app = replace(app, **changes)

    def wrap(answer):
        @functools.wraps(answer)
        def answering(req):
            try:
                return answer(req)
            except LookupError as e:
                if app.missing and isinstance(e, KeyError):
                    return req.send_json(404, {"error": str(e).strip("'")})
                said = {"error": app.unset}
                if app.status:
                    said["status"] = app.status()
                return req.send_json(409, said)
            except app.bad as e:
                return req.send_json(400, {"error": str(e)})
            except urllib.error.HTTPError as e:
                code = e.code if e.code in app.passed_on else 502
                return req.send_json(code, {"error": f"{app.name} said {e.code}", app.key: e.code})
            except app.unreachable as e:
                return req.send_json(502, {"error": f"can't reach {app.name} ({e})"})
        return answering
    return wrap


def attachment(upstream):
    """Content-Disposition for a download passed on: its file name, if the
    app gave one, but always as an attachment."""
    given = upstream.headers.get("Content-Disposition") or ""
    return "attachment" + given[given.index(";"):] if ";" in given else "attachment"


def content_type(upstream, default="application/octet-stream"):
    return (upstream.headers.get("Content-Type") or default).split(";")[0].strip().lower()
