"""Notifications: an app went offline or came back, a job finished or
failed, the disk is filling up, it's running hot, Cup found updates. The
watcher looks every minute; read and cleared from the page. What your apps
themselves tell (events, tasks, mail…) is in alerts.py."""
import json
import secrets
import threading
import time

from core.config import JOBS, NOTIFICATIONS_FILE
from core.jobs import load_actions, read_job
from core.util import write_private
from features.apps import available_apps, installed_apps
from features.device import device_info
from features.notes_mail import tell
from features.status import app_status
from features.updates import image_updates



KEEP_NOTIFICATIONS = 100
WATCH_SECONDS = 60
_notifications_lock = threading.Lock()
# Jobs worth telling you about when they finish (all of them when they fail).
NOTIFY_DONE = {"backup": "Backup finished", "update": "Homelab updated", "apply-config": "Settings applied",
               "app-install": "Installed", "app-update": "Updated",
               "maint-all": "Maintenance finished", "maint-all-volumes": "Maintenance finished", "maint-backup": "Backup finished",
               "maint-notes-backup": "Notes backed up",
               "maint-system-update": "System updated", "maint-system-cleanup": "System cleaned up",
               "maint-container-update": "Containers updated", "maint-container-cleanup": "Containers cleaned up",
               "maint-container-cleanup-volumes": "Containers cleaned up"}


def load_notifications():
    try:
        items = json.loads(NOTIFICATIONS_FILE.read_text()).get("items", [])
    except (OSError, ValueError, AttributeError):
        return []
    return [n for n in items if isinstance(n, dict)]


def notify(kind, title, body="", open_target=""):
    """Add a notification: kind is offline, online, job-done, job-failed, disk,
    heat or updates, or an app's (alerts.py); open_target what clicking it
    opens (as in widgets, or app:<one of adlerOS's own>)."""
    with _notifications_lock:
        items = load_notifications()
        items.append({"id": secrets.token_hex(6), "time": int(time.time()), "kind": kind, "title": title,
                      "body": body, "open": open_target, "read": False})
        write_private(NOTIFICATIONS_FILE, json.dumps({"items": items[-KEEP_NOTIFICATIONS:]}))
    tell(items[-1])  # by email too, if that's on


def update_notifications(change, ids=None):
    """"read" (all of them), "clear" (all, or just these ids: one, or a stack)."""
    with _notifications_lock:
        items = load_notifications()
        if change == "clear":
            items = [n for n in items if ids is not None and n.get("id") not in ids]
        else:
            for n in items:
                n["read"] = True
        write_private(NOTIFICATIONS_FILE, json.dumps({"items": items}))


class Watcher:
    """Every WATCH_SECONDS: apps that stop or start answering, jobs that end,
    a filling disk, a hot CPU, new updates from Cup. Runs in its own thread."""

    def __init__(self):
        self.down = {}  # app id -> consecutive failed checks
        self.told_down = set()
        self.started = time.time()
        self.seen_jobs = set()
        self.last = {"disk": 0, "heat": 0, "updates": 0}
        self.update_count = None

    def apps(self):
        apps = installed_apps()
        status = app_status(apps)
        for app in apps:
            if status[app["id"]]:
                self.down[app["id"]] = 0
                if app["id"] in self.told_down:
                    self.told_down.discard(app["id"])
                    notify("online", f"{app['name']} is back", "It's answering again.", "app-store")
                continue
            self.down[app["id"]] = self.down.get(app["id"], 0) + 1
            # Twice in a row, so a restart doesn't count.
            if self.down[app["id"]] == 2 and app["id"] not in self.told_down:
                self.told_down.add(app["id"])
                notify("offline", f"{app['name']} is offline", "It stopped answering. The App Store shows its logs.", "app-store")

    def jobs(self):
        actions = load_actions()
        files = list(JOBS.glob("*.json")) if JOBS.is_dir() else []
        self.seen_jobs &= {f.stem for f in files}  # the helper prunes old jobs; so do we
        for f in files:
            if f.stem in self.seen_jobs:
                continue
            job = read_job(f.stem)
            if not job or job.get("status") not in ("done", "failed"):
                continue
            self.seen_jobs.add(f.stem)
            try:
                if f.stat().st_mtime < self.started:
                    continue  # finished before adlerOS started: old news
            except OSError:
                continue
            name = job.get("action")
            if actions.get(name, {}).get("quiet"):
                continue
            app = (job.get("params") or {}).get("app")
            what = next((a["name"] for a in installed_apps() + available_apps() if a["id"] == app), app) if app else ""
            label = job.get("label") or name
            if job["status"] == "failed":
                # The helper's last words say why better than an exit code does.
                why = next((l for l in reversed(job.get("log") or []) if l.strip() and not l.startswith("$ ")), "") or job.get("error") or ""
                notify("job-failed", f"{label}{f': {what}' if what else ''} didn't work", why[:200], "settings" if not app else "app-store")
            elif name in NOTIFY_DONE:
                notify("job-done", f"{NOTIFY_DONE[name]}{f': {what}' if what else ''}", "",
                       "settings:backup" if name == "backup" else "settings:maintenance" if name.startswith("maint-") else "app-store" if app else "settings")

    def machine(self):
        info = device_info()
        now = time.time()
        disk = info.get("disk")
        if disk and disk["total"] and disk["used"] / disk["total"] >= 0.9 and now - self.last["disk"] > 86400:
            self.last["disk"] = now
            notify("disk", f"Storage is {round(100 * disk['used'] / disk['total'])}% full",
                   "Live Usage shows what's using it.", "live-usage")
        temp = info.get("temperature")
        if temp is not None and temp >= 80 and now - self.last["heat"] > 3600:
            self.last["heat"] = now
            notify("heat", f"Running hot: {round(temp)}°C", "Check the fan or the airflow around the machine.", "live-usage")

    def updates(self):
        now = time.time()
        if now - self.last["updates"] < 6 * 3600:
            return
        self.last["updates"] = now
        images = image_updates()
        if images is None:
            return
        if self.update_count is not None and len(images) > self.update_count:
            notify("updates", f"{len(images)} images have updates", "Cup found newer versions. Update apps from the App Store.", "app-store")
        self.update_count = len(images)

    def run(self):
        while True:
            for check in (self.apps, self.jobs, self.machine, self.updates):
                try:
                    check()
                except Exception as e:  # one bad check mustn't stop the others
                    print(f"watcher: {check.__name__}: {e!r}", flush=True)
            time.sleep(WATCH_SECONDS)
