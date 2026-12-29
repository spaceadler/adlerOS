"""Logging in: the password (or the one you set, as a scrypt hash), each
login signed in its cookie and ended after 15 idle minutes, wrong
passwords slowed and locked out; and admin mode, on for one login only,
for 12 hours at most."""
import hashlib
import hmac
import json
import secrets
import sys
import threading
import time

from core.config import (DATA, LOGIN_MAX_FAILS, LOGIN_WINDOW, PASSWORD, SESSION_IDLE, SESSION_SECONDS,
                         SESSION_SECRET)
from core.settings import load_settings
from core.util import write_private



ADMIN_SECONDS = 12 * 3600
_admin = {}  # a login's id -> when its admin mode turns itself off (a time.time())


def _going(sid):
    """Whether this login hasn't been logged out or left idle (_auth_lock held)."""
    last, expiry = _logins.get(sid, (0, 0))
    now = time.time()
    return expiry > now and now - last <= SESSION_IDLE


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
# The logins still going are kept in data/logins.json, and one that isn't
# there is over: logged out, idle too long, or never made here. Only its id
# is kept, which is no use without the signature.
LOGINS_FILE = DATA / "logins.json"
LOGINS_SAVE = 60  # seconds between writes of when each login was last seen


def _load_logins():
    try:
        saved = json.loads(LOGINS_FILE.read_text())
        return {sid: (float(last), int(expiry)) for sid, (last, expiry) in saved.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


_logins = _load_logins()  # login id -> (when a request last came with it, its expiry), as time.time()
_logins_saved = 0.0
_failures = {}  # client -> [times of wrong passwords]
_auth_lock = threading.Lock()


def _save_logins():
    """The logins still going, written down (_auth_lock held)."""
    global _logins_saved
    for k in [k for k in _logins if not _going(k)]:
        del _logins[k]
    _logins_saved = time.time()
    try:
        write_private(LOGINS_FILE, json.dumps(_logins))
    except OSError as e:
        print(f"can't save who's logged in: {e}", file=sys.stderr, flush=True)


def _sign(message):
    # Keyed on the secret *and* the current password (or its hash), so a
    # password change logs out every browser.
    material = load_settings().get("passwordHash") or PASSWORD
    key = hmac.new(SESSION_SECRET, material.encode(), hashlib.sha256).digest()
    return hmac.new(key, message.encode(), hashlib.sha256).hexdigest()


def new_session(sid=None):
    """A login cookie's value: a new login, or (sid) that one signed again."""
    now = time.time()
    sid, expiry = sid or secrets.token_urlsafe(16), int(now) + SESSION_SECONDS
    with _auth_lock:
        _logins[sid] = (now, expiry)
        _save_logins()
    message = f"{expiry}.{sid}"
    return f"{message}.{_sign(message)}"


def open_lately(seconds=360):
    """Whether adlerOS is open somewhere: a page asks something every four
    minutes, also in the background."""
    with _auth_lock:
        return any(_going(sid) and time.time() - last < seconds for sid, (last, _) in _logins.items())


def session_id(token, touch=False):
    """The login's id if the cookie is a live login, else "". One is over
    when it expires, when it's logged out, or when no request has come with
    it for SESSION_IDLE, adlerOS restarted meanwhile or not. touch: this
    request counts as one."""
    try:
        expiry, sid, signature = token.split(".")
        expiry = int(expiry)
    except (AttributeError, ValueError):
        return ""
    if not hmac.compare_digest(signature, _sign(f"{expiry}.{sid}")) or expiry < time.time():
        return ""
    now = time.time()
    with _auth_lock:
        if not _going(sid):
            return ""
        if touch:
            _logins[sid] = (now, _logins[sid][1])
            if now - _logins_saved >= LOGINS_SAVE:
                _save_logins()
    return sid


def revoke(token):
    """Logging out: that login is over for good, and its admin mode with it."""
    sid = session_id(token)
    if not sid:
        return
    with _auth_lock:
        _logins.pop(sid, None)
        _admin.pop(sid, None)
        _save_logins()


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
