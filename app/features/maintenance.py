"""Maintenance: your homelab's backup, update and cleanup scripts, their
logs and last results, and a schedule that starts each at its time (every
day, week, month or year), through the helper like a press of Start."""
import calendar
import datetime
import hashlib
import os
import re
import threading
import time

from core.jobs import load_actions, queue_action
from core.settings import load_settings, save_settings
from features.files import PLACES
from features.notifications import notify



# Your homelab's maintenance scripts (dev/scripts/server: aa-all_in_one.sh and the
# rest), run as root by the helper through install-maint.sh's launcher.
# Their logs (backup/logs/<prefix>-YYYY-MM-DD_HHMMSS.log, read through Root)
# say how each last went: its last INFO/WARN/FATAL line.
MAINT_TASKS = {  # task: (its logs' prefix, its script)
    "all": ("all-in-one", "aa-all_in_one.sh"), "backup": ("backup", "zz-script_backup.sh"),
    "notes-backup": ("notes-backup", "zv-notes_backup.sh"),
    "system-update": ("system-update", "zx-system_updater.sh"), "system-cleanup": ("system-cleanup", "yy-system_cleanup.sh"),
    "container-update": ("container-update", "zy-script_updater.sh"), "container-cleanup": ("container-cleanup", "xz-script_cleanup.sh"),
}
def maint_logs_dir():
    return PLACES["root"] / "backup" / "logs"


def maint_scripts_dir():
    return PLACES["root"] / "dev" / "scripts" / "server"  # install-maint.sh's default too


MAINT_LOG_LIMIT = 512 * 1024


def maint_logs(prefix):
    """That task's logs, newest first (by the date in the name: the
    *-latest.log links don't survive every copy)."""
    try:
        return sorted((p for p in maint_logs_dir().iterdir() if re.fullmatch(rf"{re.escape(prefix)}-\d{{4}}-\d{{2}}-\d{{2}}_\d{{6}}\.log", p.name)),
                      key=lambda p: p.name, reverse=True)
    except OSError:
        return []


def maint_result(path):
    """ok, warnings or failed (from its last INFO/WARN/FATAL line), or
    unfinished (still running, or stopped)."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - 16384))
            tail = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return {"result": "unknown", "line": ""}
    last = next((l for l in reversed(tail) if re.search(r"\[(INFO|WARN|FATAL)\]", l)), "")
    text = re.sub(r"^\S+ \S+ \[\w+\]\s*", "", last)
    if "[FATAL]" in last:
        result = "failed"
    elif "WITH WARNINGS" in last.upper():
        result = "warnings"
    elif re.search(r"\bOK\b|finished", last):
        result = "ok"
    else:
        result = "unfinished"
    return {"result": result, "line": text[:200]}


def maint_status():
    tasks = []
    for task, (prefix, script) in MAINT_TASKS.items():
        logs = maint_logs(prefix)
        last = None
        if logs:
            st = logs[0].stat()
            last = {"file": logs[0].name, "time": int(st.st_mtime), **maint_result(logs[0])}
        tasks.append({"task": task, "script": script, "last": last, "logs": [p.name for p in logs[:20]]})
    # Your own copies' checksums: the page compares them with what's installed.
    sums = {}
    for name in [s for _, s in MAINT_TASKS.values()] + ["homelab-stacks.conf"]:
        try:
            sums[name] = hashlib.sha256((maint_scripts_dir() / name).read_bytes()).hexdigest()
        except OSError:
            pass
    settings = load_settings()
    rules, last = settings.get("maintSchedule") or {}, settings.get("maintScheduleLast") or {}
    now = datetime.datetime.now()
    for t in tasks:
        rule = rules.get(t["task"])
        if isinstance(rule, dict):
            at = maint_time(rule, now, ahead=True)
            t["schedule"] = {**rule, "next": int(at.timestamp()) if at else None, "last": last.get(t["task"])}
    return {"tasks": tasks, "scripts": sums, "logsFound": maint_logs_dir().is_dir(),
            "timezone": os.environ.get("TZ") or None}  # schedules are in the machine's time


# Schedules (Settings → Maintenance, a task's Schedule…): the task runs on its
# own, as if you'd pressed its Start, every day, week, month or year at a
# time on the machine's clock. Set in admin mode, it then runs whether admin
# mode is on or not. adlerOS looks every 30 seconds; a time it missed (it was
# restarting, or the helper was busy with another job) still runs within
# MAINT_CATCH_UP, and after that waits for the next one.
# Settings: maintSchedule {task: rule}, maintScheduleRan {task: the time it
# last ran for}, maintScheduleLast {task: how that went}.
MAINT_REPEATS = ("day", "week", "month", "year")
MAINT_CATCH_UP = 3 * 3600
MAINT_VOLUMES = ("all", "container-cleanup")  # the tasks that can delete unused volumes too
MAINT_NAMES = {"all": "Everything", "backup": "Back up", "notes-backup": "Back up the notes", "system-update": "Update the system",
               "system-cleanup": "Clean up the system", "container-update": "Update the containers",
               "container-cleanup": "Clean up the containers"}  # as Settings names them
_maint_lock = threading.Lock()


def maint_rule(task, raw):
    """A schedule as the page sent it, checked: (rule, None) or (None, why not).
    rule: {"repeat", "time": "HH:MM", "weekday": 0 (Monday) to 6, "day": 1 to
    31, "month": 1 to 12, "volumes": true}, the last four only as it needs them."""
    whole = lambda v, lo, hi: isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi
    if not isinstance(raw, dict) or raw.get("repeat") not in MAINT_REPEATS:
        return None, "repeat: day, week, month or year"
    if not isinstance(raw.get("time"), str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", raw["time"]):
        return None, "time: HH:MM, 00:00 to 23:59"
    rule = {"repeat": raw["repeat"], "time": raw["time"]}
    if rule["repeat"] == "week":
        if not whole(raw.get("weekday"), 0, 6):
            return None, "weekday: 0 (Monday) to 6 (Sunday)"
        rule["weekday"] = raw["weekday"]
    if rule["repeat"] in ("month", "year"):
        if not whole(raw.get("day"), 1, 31):
            return None, "day: 1 to 31"
        rule["day"] = raw["day"]
    if rule["repeat"] == "year":
        if not whole(raw.get("month"), 1, 12):
            return None, "month: 1 to 12"
        if rule["day"] > calendar.monthrange(2024, raw["month"])[1]:  # a leap year: 29 February is a day
            return None, "that month hasn't that many days"
        rule["month"] = raw["month"]
    if raw.get("volumes") is True:
        if task not in MAINT_VOLUMES:
            return None, "only Everything and Clean up the containers can delete volumes"
        rule["volumes"] = True
    return rule, None


def maint_on(rule, day):
    """Whether the rule runs on that date. The 31st (or the 29th, 30th) is a
    shorter month's last day; 29 February, the 28th in other years."""
    if rule["repeat"] == "day":
        return True
    if rule["repeat"] == "week":
        return day.weekday() == rule["weekday"]
    if rule["repeat"] == "year" and day.month != rule["month"]:
        return False
    return day.day == min(rule["day"], calendar.monthrange(day.year, day.month)[1])


def maint_time(rule, now, ahead):
    """The rule's next time after now (ahead), or its last at or before now,
    on the machine's clock; None if there's none within a year."""
    hour, minute = (int(x) for x in rule["time"].split(":"))
    for d in range(370):
        day = now.date() + datetime.timedelta(days=d if ahead else -d)
        if maint_on(rule, day):
            at = datetime.datetime.combine(day, datetime.time(hour, minute))
            if (at > now) if ahead else (at <= now):
                return at
    return None


def maint_schedule_tick(now=None):
    """Starts what's due, as said above; the tasks it started."""
    now = now or datetime.datetime.now()
    started = []
    with _maint_lock:
        settings = load_settings()
        rules = settings.get("maintSchedule") or {}
        ran, last = dict(settings.get("maintScheduleRan") or {}), dict(settings.get("maintScheduleLast") or {})
        actions = None
        for task, rule in rules.items():
            if task not in MAINT_TASKS or not isinstance(rule, dict):
                continue
            due = maint_time(rule, now, ahead=False)
            if not due or ran.get(task, 0) >= due.timestamp():
                continue
            if (now - due).total_seconds() > MAINT_CATCH_UP:
                ran[task] = due.timestamp()
                last[task] = {"at": int(time.time()), "due": int(due.timestamp()), "missed": True}
                after = maint_time(rule, now, ahead=True)
                notify("job-failed", f"{MAINT_NAMES[task]} didn't run at {due:%H:%M} on {due.day} {due:%b}",
                       "adlerOS wasn't running then, or another job took the helper for hours."
                       + (f" Next: {after.day} {after:%b, %H:%M}." if after else ""), "settings:maintenance")
                continue
            actions = actions or load_actions()
            name = f"maint-{task}-volumes" if rule.get("volumes") and task in MAINT_VOLUMES else f"maint-{task}"
            if name not in actions:
                continue
            job, busy = queue_action(name, {}, actions)
            if busy:
                continue  # after that one, if it ends in time
            ran[task] = due.timestamp()
            last[task] = {"at": int(time.time()), "due": int(due.timestamp()), "job": job["id"]}
            started.append(task)
        if ran != (settings.get("maintScheduleRan") or {}):
            save_settings({"maintScheduleRan": ran, "maintScheduleLast": last})
    return started


def set_maint_schedule(task, raw):
    """A task's schedule (None: none). (status, reply). From now on: a time
    already gone today isn't run for."""
    if task not in MAINT_TASKS:
        return 400, {"error": "no such task"}
    rule, error = (None, None) if raw is None else maint_rule(task, raw)
    if error:
        return 400, {"error": error}
    with _maint_lock:
        settings = load_settings()
        rules = dict(settings.get("maintSchedule") or {})
        ran = dict(settings.get("maintScheduleRan") or {})
        if rule:
            rules[task] = rule
            gone = maint_time(rule, datetime.datetime.now(), ahead=False)
            ran[task] = gone.timestamp() if gone else 0
        else:
            rules.pop(task, None)
            ran.pop(task, None)
        save_settings({"maintSchedule": rules, "maintScheduleRan": ran})
    return 200, maint_status()


def maint_scheduler():
    """maint_schedule_tick, every 30 seconds for as long as adlerOS runs."""
    while True:
        try:
            maint_schedule_tick()
        except Exception as e:  # one bad look mustn't stop every schedule for good
            print(f"maintenance schedule: {e}", flush=True)
        time.sleep(30)
