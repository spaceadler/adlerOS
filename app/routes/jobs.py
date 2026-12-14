"""What the helper on the machine does for adlerOS: actions asked for
(start an app, update, back up…), their jobs, and the maintenance
schedule with its logs."""
from web.router import get, post

from core.jobs import load_actions, needs_admin, queue_action, read_job, recent_jobs, validate_action
from features.maintenance import (MAINT_LOG_LIMIT, MAINT_TASKS, maint_logs, maint_result, maint_status,
                                  set_maint_schedule)


@post("/api/actions")
def action(req):
    body = req.body
    actions = load_actions()
    params, error = validate_action(body.get("action"), body.get("params"), actions)
    if error:
        return req.send_json(400, {"error": error})
    if needs_admin(actions[body["action"]], params) and not req.admin():
        return req.send_json(403, {"error": "admin mode is off", "admin": True})
    job, busy = queue_action(body["action"], params, actions)
    if busy:
        return req.send_json(409, {"error": "busy", "job": busy})
    return req.send_json(202, job)


@get("/api/jobs")
def jobs(req):
    return req.send_json(200, {"jobs": recent_jobs()})


@get("/api/jobs/")
def job(req):
    found = read_job(req.rest)
    return req.send_json(200, found) if found else req.send_json(404, {"error": "no such job"})


@get("/api/maintenance")
def maintenance(req):
    return req.send_json(200, maint_status())


@get("/api/maintenance/log")
def maintenance_log(req):
    # One of a task's own logs, by its name: nothing else in that folder.
    task = MAINT_TASKS.get(req.arg("task"))
    name = req.arg("file")
    logs = maint_logs(task[0]) if task else []
    log = next((p for p in logs if p.name == name), logs[0] if logs and not name else None)
    if not log:
        return req.send_json(404, {"error": "no such log"})
    size = log.stat().st_size
    with open(log, "rb") as f:
        f.seek(max(0, size - MAINT_LOG_LIMIT))
        text = f.read().decode("utf-8", "replace")
    return req.send_json(200, {"file": log.name, "text": text, "cut": size > MAINT_LOG_LIMIT, **maint_result(log)})


@post("/api/maintenance/schedule", admin=True)
def maintenance_schedule(req):
    status, reply = set_maint_schedule(req.body.get("task"), req.body.get("schedule"))
    return req.send_json(status, reply)
