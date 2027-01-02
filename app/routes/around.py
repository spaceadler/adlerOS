"""Around this, and the search of "Connect to…". For the page only: both have
things of your private apps in them, which an AI or a key never gets this way."""
from features import around
from routes.automations import yours
from web.router import get


def apps(req):
    return [a for a in req.arg("apps").split(",") if a] or None


@get("/api/around")
@yours
def what(req):
    """?kind=&key=: what shares its day, its place or its people. day: of a thing
    that comes back, which one. apps, each: more from these. back: days."""
    return around.around(req.arg("kind"), req.arg("key")[:1000], around.zone(req.arg("tz")), req.arg("day")[:10], apps(req), int(req.arg("each") or around.EACH), int(req.arg("back") or 0) or None)


@get("/api/connect/find")
@yours
def find(req):
    """?q=: in every app, or in apps= (a,b), or only one kind=."""
    kind = req.arg("kind")
    items, away = around.searched(req.arg("q"), around.zone(req.arg("tz")), apps(req), kind, each=30 if kind else 6)
    return {"items": items, "away": away}
