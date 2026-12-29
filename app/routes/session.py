"""Logging in and out, the password, admin mode."""
import time

from core.auth import (admin_left, admin_only_for, admin_switch, forget_failures, hash_password, new_session, revoke,
                       session_id, try_password)
from core.settings import save_settings
from features.terminal import close_terminals
from web.router import get, post


@get("/api/session", public=True)
def session(req):
    return req.send_json(200, {"authenticated": req.logged_in()})


@post("/api/login", public=True, body=0)
def login(req):
    client = req.client()
    body = req.read_json()
    password = body.get("password") if body else None
    if not isinstance(password, str) or len(password) > 200:
        return req.send_json(400, {"error": "expected {\"password\": ...}"})
    right, wait = try_password(client, password)
    if wait:
        return req.send_json(429, {"error": "too many attempts", "retryAfter": wait})
    if not right:
        time.sleep(1)  # slows guessing; each request has its own thread
        return req.send_json(401, {"error": "wrong password"})
    forget_failures(client)
    # This browser's login, if it's still going (another tab of it is
    # open, or you're back within SESSION_IDLE), carries on with its
    # admin mode: every tab shares the cookie. Else a new one.
    sid = session_id(req.session_token(), touch=True)
    return req.send_json(200, {"ok": True}, [req.cookie_header(new_session(sid or None))])


@post("/api/logout", public=True, body=0)
def logout(req):
    token = req.session_token()
    if token:
        revoke(token)
    return req.send_json(200, {"ok": True}, [req.cookie_header("", 0)])


@post("/api/password")
def change_password(req):
    current, new = req.body.get("current"), req.body.get("new")
    if not isinstance(current, str) or not isinstance(new, str):
        return req.send_json(400, {"error": "expected current and new"})
    right, wait = try_password(req.client(), current)
    if wait:
        return req.send_json(429, {"error": "too many attempts", "retryAfter": wait})
    if not right:
        time.sleep(1)
        return req.send_json(401, {"error": "wrong password"})
    if not 8 <= len(new) <= 200:
        return req.send_json(400, {"error": "the new password needs 8 to 200 characters"})
    save_settings({"passwordHash": hash_password(new)})
    admin_only_for(req.login_id)
    # Every other login is now signed with the old key; this one carries
    # on (signed again, the same login: its admin mode stays).
    return req.send_json(200, {"ok": True}, [req.cookie_header(new_session(req.login_id))])


@post("/api/admin")
def set_admin(req):
    """Turning admin mode on takes your password, like sudo; off doesn't."""
    on = req.body.get("on")
    if not isinstance(on, bool):
        return req.send_json(400, {"error": "expected {\"on\": true|false}"})
    if on:
        right, wait = try_password(req.client(), req.body.get("password"))
        if wait:
            return req.send_json(429, {"error": "too many attempts", "retryAfter": wait})
        if not right:
            time.sleep(1)
            return req.send_json(401, {"error": "wrong password"})
    still_on = admin_switch(req.login_id, on)
    if not on and not still_on:
        close_terminals()  # you turned it off, and no other login has it on: its shells go too
    return req.send_json(200, {"ok": True, "admin": on, "adminLeft": admin_left(req.login_id)})
