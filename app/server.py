#!/usr/bin/env python3
"""adlerOS, the home screen: the web app in ./static plus a small JSON API.

Standard library only, so the container is a stock Python image with this
folder mounted read-only. How it's laid out:

    server.py     this: starts everything
    web/          answering requests: who may (handler.py), which function
                  answers which address (router.py), the page's scripts and
                  styles joined into one of each (joined.py), other apps' errors
                  (upstream.py), who's allowed in at all (network.py)
    routes/       every address the page uses, one file per window: each
                  address a short function that calls into features/
    features/     what adlerOS knows and does: apps, files, music, notes…
    core/         what everything shares: config, settings, logins and
                  admin mode, the helper's jobs
    static/       the page: HTML, CSS and JS, no build step

Everything under /api needs a login, except what the lock screen uses
(routes marked public). This app never changes the machine itself: that's
a request queued for the helper on the host (core/jobs.py, agent/).
"""
import os
import threading
import time
from http.server import ThreadingHTTPServer

from web.handler import Request

import routes  # noqa: F401  (every route file, each claiming its addresses: web/router.py)

from core.auth import ADMIN_SECONDS
from core.config import ICONS, JOBS, PORT, QUEUE
from core.settings import load_settings, migrate_settings, save_settings
from features.alerts import start_alerts
from features.automations_run import automations_keeper
from features.suggest import suggest_keeper
from features.chats_sync import start_chats
from features.notes_mail import start_notes_mail
from features.house import start_house
from features.house_days import house_keeper
from features import time_away, time_tasks  # noqa: F401  (each a way to wait: features/time_watch.py)
from features.time_alarm import evening
from features.time_watch import start_time
from features.birthdays import birthdays_keeper
from features.news import news_alone
from features.news_local import news_keeper
from features.places import places_keeper
from features.shots import shots_keeper
from features.kept_counts import counts_keeper
from features.device import cpu_usage
from features.maintenance import maint_scheduler
from features.notifications import Watcher
from features.search import search_indexer
from web.joined import page
from web.network import ALLOWED_NETWORKS


class Server(ThreadingHTTPServer):
    # New connections that may wait to be accepted. Python's own is 5, and a
    # page sent one file at a time asks for about 100 at once: behind a proxy the rest were
    # reset (502), and the home screen never started.
    request_queue_size = 512


def main():
    for folder in (ICONS, QUEUE, JOBS):
        folder.mkdir(parents=True, exist_ok=True)
    cpu_usage()  # first sample, so the first Settings view has a reading
    saved = load_settings()
    if saved.get("admin") is True and "adminUntil" not in saved:
        save_settings({"adminUntil": time.time() + ADMIN_SECONDS})  # on from before it timed out: from now
    threading.Thread(target=Watcher().run, name="watcher", daemon=True).start()
    start_notes_mail()
    start_alerts()
    start_house()
    start_time(evening)
    start_chats()
    threading.Thread(target=house_keeper, name="house-days", daemon=True).start()
    threading.Thread(target=birthdays_keeper, name="birthdays", daemon=True).start()
    threading.Thread(target=news_keeper, args=(news_alone,), name="news", daemon=True).start()
    threading.Thread(target=places_keeper, name="places", daemon=True).start()
    threading.Thread(target=shots_keeper, name="shots", daemon=True).start()
    threading.Thread(target=counts_keeper, name="counts", daemon=True).start()
    threading.Thread(target=automations_keeper, name="automations", daemon=True).start()
    threading.Thread(target=suggest_keeper, name="suggestions", daemon=True).start()
    threading.Thread(target=search_indexer, name="search", daemon=True).start()
    threading.Thread(target=maint_scheduler, name="maintenance", daemon=True).start()
    threading.Thread(target=page, name="joining", daemon=True).start()  # so the first visit doesn't wait for it
    server = Server(("0.0.0.0", PORT), Request)
    server.daemon_threads = True
    print(f"adlerOS on :{PORT}, for {os.environ.get('ADLEROS_NETWORKS') or 'anyone'}" if ALLOWED_NETWORKS
          else f"adlerOS on :{PORT}", flush=True)
    migrate_settings()
    server.serve_forever()


if __name__ == "__main__":
    main()
