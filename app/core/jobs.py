"""Asking the helper on the machine (agent/agent.py) to do something:
the actions it allows (agent/actions.json), each request checked against
them and queued as a file in data/agent/queue, and the jobs it reports."""
import json
import re
import secrets
import threading
import time

from core.config import ACTION_FILES, JOBS, JOB_ID, JOB_STALE_SECONDS, MODE, QUEUE
from core.util import stamp, write_private
from features.apps import installed_apps



def load_actions():
    """adlerOS's actions, plus the homelab's; the first file to name one wins.
    Ones for the other kind of install are left out."""
    merged = {}
    for path in ACTION_FILES:
        try:
            actions = json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        for k, v in actions.items():
            if not k.startswith("_") and isinstance(v, dict) and v.get("mode", MODE) == MODE:
                merged.setdefault(k, v)
    return merged


def needs_admin(spec, params):
    """Whether an action may only run in admin mode (its "admin" in actions.json)."""
    rule = spec.get("admin")
    if rule == "core":
        app = next((a for a in installed_apps() if a["id"] == (params or {}).get("app")), None)
        return bool(app and app["genre"] == "core")
    return rule is True


def action_summary(actions):
    """What the page needs to know about each action: no steps, no commands."""
    return {name: {"label": spec.get("label", name), "description": spec.get("description", ""),
                   "admin": spec.get("admin", False),
                   "params": {p: {k: rule.get(k) for k in ("pattern", "maxLength", "optional")}
                              for p, rule in spec.get("params", {}).items()}}
            for name, spec in actions.items()}


def validate_action(name, params, actions):
    """(clean params, None) or (None, error). The helper checks again, and more."""
    spec = actions.get(name) if isinstance(name, str) else None
    if not spec:
        return None, "unknown action"
    params = params or {}
    if not isinstance(params, dict):
        return None, "params must be an object"
    rules = spec.get("params", {})
    if set(params) - set(rules):
        return None, "unknown parameter"
    clean = {}
    for key, rule in rules.items():
        if key not in params:
            if rule.get("optional"):
                continue
            return None, f"missing {key}"
        value = params[key]
        if (not isinstance(value, str) or len(value) > rule.get("maxLength", 256)
                or not re.fullmatch(rule["pattern"], value)):
            return None, f"invalid {key}"
        clean[key] = value
    return clean, None


def read_job(job_id):
    if not JOB_ID.fullmatch(job_id):
        return None
    try:
        job = json.loads((JOBS / f"{job_id}.json").read_text())
    except (OSError, ValueError):
        return None
    return job if isinstance(job, dict) else None


def recent_jobs(limit=10):
    try:
        files = sorted(JOBS.glob("*.json"), key=lambda p: p.lstat().st_mtime, reverse=True)[:limit]
    except OSError:
        return []
    jobs = []
    for f in files:
        job = read_job(f.stem)
        if job:
            jobs.append({k: job.get(k) for k in ("id", "action", "params", "label", "status", "requested", "finished", "error")})
    return jobs


def unfinished_jobs():
    cutoff = time.time() - JOB_STALE_SECONDS
    for f in JOBS.glob("*.json") if JOBS.is_dir() else []:
        try:
            if f.lstat().st_mtime < cutoff:
                continue
        except OSError:
            continue
        job = read_job(f.stem)
        if job and job.get("status") in ("queued", "running"):
            yield job


def busy_job(actions):
    """An unfinished job, if there is one: the helper does one thing at a time.
    Quiet actions (status checks) don't count; they just wait their turn."""
    for job in unfinished_jobs():
        if not actions.get(job.get("action"), {}).get("quiet"):
            return job
    return None


_queue_lock = threading.Lock()


def queue_action(name, params, actions):
    with _queue_lock:
        if actions[name].get("quiet"):
            # The same check already waiting: share it rather than pile up.
            for job in unfinished_jobs():
                if job.get("action") == name and job.get("params", {}) == params:
                    return job, None
        else:
            busy = busy_job(actions)
            if busy:
                return None, busy
        QUEUE.mkdir(parents=True, exist_ok=True)
        JOBS.mkdir(parents=True, exist_ok=True)
        job_id = secrets.token_hex(16)
        job = {"id": job_id, "action": name, "params": params, "label": actions[name].get("label", name),
               "status": "queued", "requested": stamp(), "started": None, "finished": None, "exitCode": None,
               "error": None, "log": []}
        write_private(JOBS / f"{job_id}.json", json.dumps(job))
        request = {"id": job_id, "action": name, "params": params, "requested": job["requested"]}
        write_private(QUEUE / f"{job_id}.json", json.dumps(request))
        return job, None
