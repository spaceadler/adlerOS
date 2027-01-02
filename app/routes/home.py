"""The page itself, and the desktop around it: the apps and their icons,
the wallpaper, widgets, notifications, image updates, and whether an app
can open in a window."""
import ical
from web.joined import FOREVER, unhash
from web.router import get, post

from core.auth import admin_left
from core.config import HOMELAB_ENV, ICON_CSP, MODE
from core.settings import display_name, load_settings, save_settings, search_url
from core.util import read_env_file
from features.apps import available_apps, built_on, installed_apps
from features.frames import frame_answer
from features.home import (app_folders, app_order, collection_choices, collections, dock_icon_path, dock_pins,
                           home_pages, homes_before, placed)
from features.icons import app_icon
from features.notifications import load_notifications, update_notifications
from features.status import app_status
from features.updates import image_updates
from features.wallpaper import selected_wallpaper_id, wallpaper_path
from features.widgets import selected_widgets, widget_data


@get("/healthz", public=True)
def healthz(req):
    return req.send(200, b"ok")


@get("/", public=True)
def page(req):
    return req.serve_page()


@get("/index.html", public=True)
def page_by_name(req):
    return req.serve_page()


@get("/static/", public=True)
def static(req):
    return req.serve_static(req.rest)


@get("/api/wallpaper", public=True)
def wallpaper(req):
    # The chosen one is public: the lock screen shows it too, blurred.
    # Any other is a picture in your storage, so only once you're in.
    wanted = req.arg("id", None)
    if wanted and wanted != selected_wallpaper_id() and not req.logged_in():
        return req.send_json(401, {"error": "login required"})
    image = wallpaper_path(wanted or selected_wallpaper_id())
    return req.serve_file(image) if image else req.send(404, b"no such wallpaper")


@get("/api/dock-icon/", public=True)
def dock_icon(req):
    name, forever = unhash(req.rest)
    icon = dock_icon_path(name)
    if not icon:
        return req.send(404, b"no such icon")
    return req.serve_file(icon, FOREVER if forever else "no-cache", ICON_CSP)


@get("/api/apps")
def apps(req):
    apps = placed(installed_apps())
    status = app_status(apps)
    env = read_env_file(HOMELAB_ENV)
    return req.send_json(200, {"name": display_name(), "searchUrl": search_url(), "webHere": load_settings().get("webHere") is True, "dock": dock_pins(),
                               "folders": app_folders({a["id"] for a in apps}),
                               "admin": req.admin(), "adminLeft": admin_left(req.login_id), "mode": MODE,
                               "welcomed": bool(load_settings().get("welcomed")),
                               "keys": load_settings().get("keys") or {},
                               "collections": collections(apps), "order": app_order(),
                               "homePages": home_pages(), "homeBefore": bool(homes_before()),
                               "choices": collection_choices(), "builtOn": built_on(),
                               "host": {"tsIp": env.get("TS_IP", ""), "domain": env.get("DOMAIN", "")},
                               "apps": [
        {"id": a["id"], "name": a["name"], "about": a["about"], "genre": a["genre"],
         "url": a["url"], "hasIcon": a["icon"].startswith("di:") or a["url"].startswith("http"), "icon": a["icon"],
         "imported": bool(a.get("imported")), "note": a.get("note", ""), "up": status[a["id"]],
         "home": a.get("home"), "known": a.get("known", ""), "site": bool(a.get("site"))} for a in apps],
        "available": [{"id": a["id"], "name": a["name"], "about": a["about"], "genre": a["genre"],
                       "hasIcon": a["icon"].startswith("di:"), "icon": a["icon"],
                       "imported": bool(a.get("imported")), "store": bool(a.get("store"))}
                      for a in available_apps()]})


@get("/api/icon/")
def app_icon_image(req):
    icon = app_icon(req.rest)
    if not icon:
        return req.send(404, b"no icon")
    ctype, data = icon
    return req.send(200, data, ctype, [("Cache-Control", "private, max-age=604800")], csp=ICON_CSP)


@get("/api/widgets")
def widgets(req):
    return req.send_json(200, {"selected": selected_widgets(), "data": widget_data()})


@get("/api/frame/")
def frame(req):
    """Whether an app can open in a window (desktop mode)."""
    app = next((a for a in installed_apps() if a["id"] == req.rest), None)
    if not app:
        return req.send_json(404, {"error": "no such app"})
    return req.send_json(200, frame_answer(app, req.headers.get("Host", ""), req.arg("secure", "0") == "1"))


@get("/api/updates")
def updates(req):
    images = image_updates()
    return req.send_json(200, {"checked": images is not None, "images": images or []})


@get("/api/notifications")
def notifications(req):
    # The page's time zone, for "today" and an event's time (alerts.py).
    tz = req.arg("tz")
    if tz and len(tz) <= 64 and tz != load_settings().get("tz") and ical.named_zone(tz):
        save_settings({"tz": tz})
    items = load_notifications()[::-1]
    return req.send_json(200, {"items": items, "unread": sum(not n.get("read") for n in items)})


@post("/api/notifications")
def notifications_change(req):
    body = req.body
    if body.get("read") == "all":
        update_notifications("read")
    elif body.get("clear") is True:
        update_notifications("clear")
    elif isinstance(body.get("clear"), list) and all(isinstance(i, str) for i in body["clear"]):
        update_notifications("clear", set(body["clear"]))
    else:
        return req.send_json(400, {"error": "expected {\"read\": \"all\"}, {\"clear\": true} or {\"clear\": [ids]}"})
    return req.send_json(200, {"ok": True})
