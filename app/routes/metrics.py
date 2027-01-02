"""Metrics: everything that's counted about you, and its switches. For the page
only: a tool asks adlerOS through the same addresses (mcp/ask.py), but it has
no login, so no AI, key or automation can look here or change a switch."""
import datetime as dt

import ical
from features import metrics_page, texting
from routes.automations import yours
from web.router import get, post


@get("/api/metrics")
@yours
def every(req):
    return metrics_page.listed()


def body(req):
    if not isinstance(req.body, dict):
        raise ValueError("an object")
    return req.body


@post("/api/metrics/turn")
@yours
def turn(req):
    """{id, on}, or {group, on}."""
    return metrics_page.turn(body(req).get("id"), body(req).get("group"), body(req).get("on"))


@post("/api/metrics/forget")
@yours
def forget(req):
    """{id}: deletes what's kept of one that's off."""
    return metrics_page.forget(body(req).get("id"))


@get("/api/metrics/texting")
@yours
def mood_and_texting(req):
    """?from=&to=&tz=&person=: your mood and the messages of each day."""
    return texting.beside(req.arg("from"), req.arg("to"), ical.named_zone(req.arg("tz")[:64]) or dt.timezone.utc, req.arg("person")[:300])
