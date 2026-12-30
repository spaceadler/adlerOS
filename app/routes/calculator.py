"""What was worked out in Calculator, to keep with its day, and clearing it."""
import sqlite3

from web.router import post

from features.calculations import forget, keep

SENT = 512 * 1024


def answered(req, make):
    try:
        return req.send_json(200, make())
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": f"expected {e}"})
    except (sqlite3.Error, OSError) as e:
        return req.send_json(500, {"error": f"what Calculator keeps can't be reached ({e})"})


@post("/api/calculator/keep", body=SENT)
def keep_these(req):
    """{items: [{id, at, day, hour, view, kind, text, said, value}]}"""
    return answered(req, lambda: keep(req.body.get("items")))


@post("/api/calculator/forget")
def clear(req):
    """{view: basic|sci|graph}, or nothing for all of it."""
    return answered(req, lambda: forget(req.body.get("view")))
