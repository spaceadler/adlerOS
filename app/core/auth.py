"""Logging in: the password (or the one you set, as a scrypt hash), each
login signed in its cookie and ended after 15 idle minutes, wrong
passwords slowed and locked out; and admin mode, on for one login only,
for 12 hours at most."""
import hashlib
import hmac
import secrets
import threading
import time

from core.config import (LOGIN_MAX_FAILS, LOGIN_WINDOW, PASSWORD, SESSION_IDLE, SESSION_SECONDS,
                         SESSION_SECRET)
from core.settings import load_settings



ADMIN_SECONDS = 12 * 3600
_admin = {}  # a login's id -> when its admin mode turns itself off (a time.time())


def _going(sid):
    """Whether this login hasn't been logged out or left idle (_auth_lock held)."""
    last = _seen.get(sid)
    return bool(last) and sid not in _revoked and time.monotonic() - last[0] <= SESSION_IDLE


def admin_until(sid):
    """When this login's admin mode turns itself off, or 0 when it's off."""
    with _auth_lock:
        until = _admin.get(sid, 0) if _going(sid) else 0
    return until if until > time.time() else 0


def admin_left(sid):
    """Seconds until this login's admin mode turns itself off (0: it's off),
    for the page: its clock needn't agree with this one."""
    return max(0, round(admin_until(sid) - time.time()))


def admin_on(sid):
    """Admin mode: restart and shut down, delete apps, stop core and network
    apps, the terminal. Each login (a browser, a device) turns it on for
    itself, with your password, and it's off again when you turn it off, when
    that login ends, or ADMIN_SECONDS later, in case you forget. Its shells
    keep running meanwhile, out of reach until it's back on. Kept in memory:
    a restart of adlerOS turns it off everywhere."""
    return admin_until(sid) > 0


def admin_switch(sid, on):
    """Turns this login's admin mode on or off. Whether any login still has
    it on (then turning it off here leaves the shells running)."""
    now = time.time()
    with _auth_lock:
        if on:
            _admin[sid] = now + ADMIN_SECONDS
        else:
            _admin.pop(sid, None)
        for k in [k for k, until in _admin.items() if until <= now or not _going(k)]:
            del _admin[k]
        return bool(_admin)


def admin_only_for(sid):
    """Admin mode off for every login but this one (the password changed, so
    the others are over). An open terminal of theirs stops within seconds."""
    with _auth_lock:
        for k in [k for k in _admin if k != sid]:
            del _admin[k]


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def password_ok(password):
    stored = load_settings().get("passwordHash")
    if stored:
        try:
            _, salt, digest = stored.split("$")
            given = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32)
        except ValueError:
            return False
        return hmac.compare_digest(given.hex(), digest)
    return hmac.compare_digest(password.encode(), PASSWORD.encode())


# A login is a signed cookie: "<expiry>.<id>.<signature>". Its id stays the
# same while the login lasts (signed again after a password change), and
# its admin mode is kept under it.
_revoked = {}  # login id -> expiry, so logging out ends that login for good
_seen = {}  # login id -> (when a request last came with it: time.monotonic(), its expiry)
_failures = {}  # client -> [times of wrong passwords]
_auth_lock = threading.Lock()


def _sign(message):
    # Keyed on the secret *and* the current password (or its hash), so a
    # password change logs out every browser.
    material = load_settings().get("passwordHash") or PASSWORD
    key = hmac.new(SESSION_SECRET, material.encode(), hashlib.sha256).digest()
    return hmac.new(key, message.encode(), hashlib.sha256).hexdigest()


def new_session(sid=None):
    """A login cookie's value: a new login, or (sid) that one signed again."""
    now = time.time()
    with _auth_lock:  # logins that expired can't come back: forget them
        for k in [k for k, (_, exp) in _seen.items() if exp < now]:
            del _seen[k]
    message = f"{int(now) + SESSION_SECONDS}.{sid or secrets.token_urlsafe(16)}"
    return f"{message}.{_sign(message)}"


def session_id(token, touch=False):
    """The login's id if the cookie is a live login, else "". One is over
    when it expires, when it's logged out, or when no request has come with
    it for SESSION_IDLE. touch: this request counts as one. A login this
    server hasn't seen yet (it was just made, or adlerOS restarted) starts
    counting now."""
    try:
        expiry, sid, signature = token.split(".")
        expiry = int(expiry)
    except (AttributeError, ValueError):
        return ""
    if not hmac.compare_digest(signature, _sign(f"{expiry}.{sid}")) or expiry < time.time():
        return ""
    now = time.monotonic()
    with _auth_lock:
        last = _seen.get(sid)
        if sid in _revoked or (last and now - last[0] > SESSION_IDLE):
            return ""
        if touch or not last:
            _seen[sid] = (now, expiry)
    return sid


def revoke(token):
    """Logging out: that login is over for good, and its admin mode with it."""
    sid = session_id(token)
    if not sid:
        return
    now = time.time()
    with _auth_lock:
        for k in [k for k, exp in _revoked.items() if exp < now]:
            del _revoked[k]
        _revoked[sid] = int(token.split(".")[0])
        _admin.pop(sid, None)


def try_password(client, password):
    """(whether it's the password, seconds until this client may try again).
    A try counts as a wrong one from before it's checked until it turns out
    right, so many sent at once can't all get in ahead of the count."""
    now = time.time()
    with _auth_lock:
        recent = [t for t in _failures.get(client, []) if now - t < LOGIN_WINDOW]
        _failures[client] = recent
        if len(recent) >= LOGIN_MAX_FAILS:
            return False, int(LOGIN_WINDOW - (now - recent[0])) + 1
        recent.append(now)
    if not isinstance(password, str) or len(password) > 200 or not password_ok(password):
        return False, 0
    with _auth_lock:
        if now in _failures.get(client, []):
            _failures[client].remove(now)
    return True, 0


def forget_failures(client):
    with _auth_lock:
        _failures.pop(client, None)
