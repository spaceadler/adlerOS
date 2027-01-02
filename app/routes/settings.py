"""Settings: what the window shows, and every change it (and the home
screen, by dragging) makes: your name, the dock, folders, the order of
apps, widgets, web search, the wallpaper, where an app shows."""
import os
import re
import time

from web.router import get, post

from core.auth import admin_left
from core.config import ADLEROS_VERSION, DOCK_MAX_PINS, HOMELAB_ENV, HOMELAB_MODE, MODE, STANDALONE_ENV
from core.jobs import action_summary, load_actions, recent_jobs
from core.settings import display_name, load_settings, save_settings, search_url
from core.util import read_env_file
from features.leave import WAYS, leave_by
from features.alerts import ALERTS, LEADS, alert_settings, valid_alerts
from features.apps import installed_apps
from features.birthdays import birthdays_changed, birthdays_on
from features.device import backups_info, device_info
from features.home import (BUILTIN_PINS, FOLDER_ID, app_folders, app_order, arranged, collection_choices, own_page_ids,
                           placements, put_back, valid_search_url)
from features.mail import MailError
from features.notes_mail import note_state, send_notes, valid_note_settings
from features.wallpaper import selected_wallpaper_id, wallpaper_options, wallpaper_path
from features.widgets import widget_catalog


@get("/api/settings")
def settings(req):
    if HOMELAB_MODE:
        env = read_env_file(HOMELAB_ENV)
        config = {k: env.get(k, "") for k in ("DOMAIN", "TZ", "URL_SCHEME", "TS_IP", "VAULT_HOST", "STORAGE_DIR")}
    else:
        # Standalone: adlerOS's .env as it is now (the helper changes it,
        # the welcome's compose folders say), else as compose handed it in.
        env = read_env_file(STANDALONE_ENV) if STANDALONE_ENV.is_file() else os.environ
        config = {k: env.get(k, "") for k in ("ADLEROS_HOST", "COMPOSE_ROOTS", "APPS_DIR", "TZ", "STORAGE_DIR")}
    return req.send_json(200, {
        "mode": MODE,
        "version": ADLEROS_VERSION,
        "name": display_name(),
        "searchUrl": search_url(),
        "wallpaper": {"selected": selected_wallpaper_id(), "options": wallpaper_options()},
        "config": config,
        "webHere": load_settings().get("webHere") is True,
        "birthdays": birthdays_on(),
        "leave": leave_by(),
        "alerts": {**alert_settings(), "mail": note_state(), "apps": [{"id": k, "name": a[2], "tells": a[3]} for k, a in ALERTS.items()], "leads": LEADS},
        "appCount": len(installed_apps()),
        "device": device_info(),
        "backups": backups_info(),  # a homelab's, or through Root (standalone)
        "actions": action_summary(load_actions()),
        "jobs": recent_jobs(),
        "passwordChanged": bool(load_settings().get("passwordHash")),
        "admin": req.admin(),
        "adminLeft": admin_left(req.login_id),
    })


@post("/api/settings", body=32 * 1024)
def update_settings(req):
    body = req.body
    changes = {}
    if "name" in body:
        name = body["name"]
        if not isinstance(name, str) or len(name) > 40 or not name.isprintable():
            return req.send_json(400, {"error": "name: up to 40 printable characters"})
        changes["name"] = name.strip()
    if "dock" in body:
        pins, installed = body["dock"], {a["id"] for a in installed_apps()}
        if not isinstance(pins, list) or len(pins) > DOCK_MAX_PINS or len(set(map(str, pins))) != len(pins):
            return req.send_json(400, {"error": f"dock: up to {DOCK_MAX_PINS} different apps"})
        if not all(isinstance(a, str) and (a in installed or a in BUILTIN_PINS) for a in pins):
            return req.send_json(400, {"error": "dock: only installed apps and adlerOS's own can be pinned"})
        changes["dock"] = pins
    if "folders" in body:
        # Every folder at once: {id: {name, collection, apps}}; an app in
        # one folder at most.
        folders, ids = body["folders"], {a["id"] for a in installed_apps()}
        choices = {c["id"] for c in collection_choices()}
        seen, ok = set(), isinstance(folders, dict) and len(folders) <= 60
        for fid, f in folders.items() if ok else []:
            apps = f.get("apps") if isinstance(f, dict) else None
            name = f.get("name") if isinstance(f, dict) else None
            ok = (isinstance(fid, str) and bool(FOLDER_ID.fullmatch(fid)) and isinstance(name, str)
                  and 0 < len(name.strip()) <= 30 and name.isprintable() and f.get("collection") in choices
                  and isinstance(apps, list) and 0 < len(apps) <= 100 and len(set(map(str, apps))) == len(apps)
                  and all(isinstance(a, str) and a in ids and a not in seen for a in apps))
            if not ok:
                break
            seen |= set(apps)
        if not ok:
            return req.send_json(400, {"error": "folders: {id: {name: up to 30 characters, collection, apps: installed apps, each in one folder}}"})
        changes["folders"] = {fid: {"name": f["name"].strip(), "collection": f["collection"], "apps": f["apps"]}
                              for fid, f in folders.items()}
    if "order" in body:
        # One or more collections' new arrangement, merged into the rest.
        # A folder takes its place as "folder:<id>".
        order = body["order"]
        folder_ids = set(changes["folders"] if "folders" in changes else app_folders())
        # adlerOS's own apps too: the home screen's first page is theirs.
        ids = {a["id"] for a in installed_apps()} | {f"folder:{f}" for f in folder_ids} | set(BUILTIN_PINS)
        if (not isinstance(order, dict) or not order or len(order) > 50
                or not all(isinstance(c, str) and re.fullmatch(r"[a-z0-9-]{1,40}", c) for c in order)
                or not all(isinstance(v, list) and len(v) <= 200 and len(set(map(str, v))) == len(v)
                           and all(isinstance(a, str) and a in ids for a in v) for v in order.values())):
            return req.send_json(400, {"error": "order: {collection: [installed app ids]}"})
        changes["order"] = {**app_order(), **order}
    if "arrange" in body:
        # adlerOS's own pages by kind: {page: [its own apps' ids]}, each app
        # once; null puts them back as they were.
        order = body["arrange"]
        if "order" in body:
            return req.send_json(400, {"error": "arrange and order: one at a time"})
        if order is None:
            back = put_back()
            if not back:
                return req.send_json(409, {"error": "There's no earlier arrangement to go back to."})
            changes.update(back)
        else:
            lists = list(order.values()) if isinstance(order, dict) else []
            apps = [a for v in lists if isinstance(v, list) for a in v]
            if (not lists or not set(order) <= own_page_ids() or not all(isinstance(v, list) for v in lists)
                    or not all(isinstance(a, str) and a in BUILTIN_PINS for a in apps) or len(set(apps)) != len(apps)):
                return req.send_json(400, {"error": "arrange: {page: [adlerOS's own apps, each once]}, or null"})
            changes.update(arranged(order))
    if "widgets" in body:
        chosen, catalog = body["widgets"], widget_catalog()
        if (not isinstance(chosen, list) or len(chosen) > catalog["max"]
                or not all(isinstance(w, str) and w in catalog["ids"] for w in chosen)
                or len(set(chosen)) != len(chosen)):
            return req.send_json(400, {"error": f"widgets: up to {catalog['max']} different widgets"})
        changes["widgets"] = chosen
    if "searchUrl" in body:
        if not valid_search_url(body["searchUrl"]):
            return req.send_json(400, {"error": "web search: an http(s) address containing {QUERY}"})
        changes["searchUrl"] = body["searchUrl"]
    if "webHere" in body:
        if not isinstance(body["webHere"], bool):
            return req.send_json(400, {"error": "webHere: true or false"})
        changes["webHere"] = body["webHere"]
    if "birthdays" in body:
        if not isinstance(body["birthdays"], bool):
            return req.send_json(400, {"error": "birthdays: true or false"})
        changes["birthdays"] = body["birthdays"]
    if "leave" in body:
        if body["leave"] != "" and body["leave"] not in WAYS:
            return req.send_json(400, {"error": "leave: car, bike, foot or nothing"})
        changes["leave"] = body["leave"]
    if "keys" in body:
        # Shortcuts moved to other keys (static/keys.js): {shortcut: [keys]}.
        keys = body["keys"]
        if not isinstance(keys, dict) or len(keys) > 300 or not all(
                re.fullmatch(r"[a-z-]{1,20}\.[a-z0-9-]{1,30}", k) and isinstance(v, list) and len(v) <= 4
                and all(isinstance(x, str) and 0 < len(x) <= 40 for x in v) for k, v in keys.items()):
            return req.send_json(400, {"error": "keys: {shortcut: [keys]}"})
        changes["keys"] = keys
    if "alerts" in body:
        if isinstance(body["alerts"], dict) and not valid_note_settings(body["alerts"].get("mail", {})):
            return req.send_json(400, {"error": "That isn't one email address."})
        if not valid_alerts(body["alerts"]):
            return req.send_json(400, {"error": "alerts: {off: [apps], lead: minutes before an event}"})
        had = alert_settings()
        changes["alerts"] = {**had, **body["alerts"], "mail": {**had["mail"], **body["alerts"].get("mail", {})}}
    if "wallpaper" in body:
        if not wallpaper_path(body["wallpaper"]):
            return req.send_json(400, {"error": "no such wallpaper"})
        changes["wallpaper"] = body["wallpaper"]
    if "place" in body:
        # {"app": id, "collection": c}: the app shows in c from now on;
        # null (or its own collection) puts it back.
        place, apps = body["place"], {a["id"]: a for a in installed_apps()}
        choices = {c["id"] for c in collection_choices()}
        if (not isinstance(place, dict) or place.get("app") not in apps
                or not (place.get("collection") is None or place.get("collection") in choices)):
            return req.send_json(400, {"error": "place: {app: an installed app, collection: one of the collections, or null}"})
        mine = placements()
        if place["collection"] in (None, apps[place["app"]]["genre"]):
            mine.pop(place["app"], None)
        else:
            mine[place["app"]] = place["collection"]
        changes["placed"] = mine
        # Out of any folder of where it was (a folder lives in one collection).
        if "folders" not in body:
            folders = app_folders()
            for f in folders.values():
                if place["app"] in f["apps"]:
                    f["apps"].remove(place["app"])
            changes["folders"] = {k: f for k, f in folders.items() if f["apps"]}
    if "welcomed" in body:
        # The first-run welcome: seen (or skipped), so it doesn't come back.
        if not isinstance(body["welcomed"], bool):
            return req.send_json(400, {"error": "welcomed: true or false"})
        changes["welcomed"] = body["welcomed"]
    if not changes:
        return req.send_json(400, {"error": "nothing to change"})
    save_settings(changes)
    if "birthdays" in changes:
        birthdays_changed()
    return req.send_json(200, {"ok": True})


@post("/api/settings/alert-mail")
def alert_mail(req):
    """One notification by email now, to see that it arrives."""
    try:
        send_notes([{"kind": "test", "title": "Notifications by email work", "body": "This is how one looks.", "time": int(time.time())}])
    except MailError as e:
        return req.send_json(e.status, {"error": str(e)})
    return req.send_json(200, {"ok": True})
