"""Notifications by email, for when adlerOS isn't in front of you: from one
of the accounts in Mail, to an address you give (your own when you don't).
Off until you turn it on in Settings, which apps too.

Some come together, so what's told within a few seconds is one email. Mail's
own never go out, or each would bring the next. Nothing is put in Sent."""
import threading
import time

from core.auth import open_lately
from core.settings import load_settings
from features.mail import MailError, accounts, addresses
from features.mail_send import compose, hand_over, recipients

# What can be mailed: the app, its name, what it tells. The kinds of
# notification (notifications.py) it covers.
TELLS = {
    "calendar": ("Calendar", "Events about to start, and when to leave", ("calendar",)),
    "tasks": ("Tasks", "What's due", ("tasks",)),
    "contacts": ("Contacts", "Birthdays", ("contacts",)),
    "chats": ("Chats", "New messages, in which chat and from whom", ("chats",)),
    "documents": ("Documents", "A day to pay, cancel or answer by", ("documents",)),
    "home": ("Home", "Smoke, gas, water, alarms and low batteries", ("home", "home-alarm")),
    "machine": ("This machine", "An app that's down or back, a job that failed, a full disk, heat", ("offline", "online", "job-failed", "disk", "heat")),
    "podcasts": ("Podcasts", "New episodes", ("podcasts",)),
    "videos": ("Videos", "New films and episodes", ("videos",)),
    "news": ("News", "A site that stopped working", ("news",)),
    "sync": ("Sync", "A folder that can't be synced, and a new device that asks", ("sync",)),
    "week": ("Your Week and Your Year", "When one is ready", ("week", "year")),
    "done": ("Finished jobs", "Backups and updates that went well, and updates that wait", ("job-done", "updates")),
}
APP_OF = {kind: app for app, (_, _, kinds) in TELLS.items() for kind in kinds}
FIRST = ("calendar", "tasks", "contacts", "documents", "home", "machine")  # ticked to begin with
NAME = "adlerOS"  # who they're from, so Mail doesn't tell you about them again
TOGETHER = 15  # seconds to wait for more
AN_HOUR = 20  # emails at most; the rest wait and go as one
AGAIN = (60, 300, 1800)  # seconds until another try, after one that failed
MOST = 200  # waiting ones kept

_waiting, _sent = [], []
_something = threading.Condition()
state = {"error": "", "sent": 0}


def note_settings():
    """{on, account, from, to, apps, away}, whatever the file holds. from: which
    of the account's addresses, its main one when empty."""
    got = (load_settings().get("alerts") or {}) if isinstance(load_settings().get("alerts"), dict) else {}
    got = got.get("mail") if isinstance(got.get("mail"), dict) else {}
    apps = got.get("apps")
    return {"on": got.get("on") is True, "account": str(got.get("account") or ""), "from": str(got.get("from") or ""), "to": str(got.get("to") or ""),
            "apps": [a for a in apps if a in TELLS] if isinstance(apps, list) else list(FIRST), "away": got.get("away") is True}


def valid_note_settings(value):
    if not isinstance(value, dict) or set(value) - {"on", "account", "from", "to", "apps", "away"} or not all(isinstance(value.get(k, False), bool) for k in ("on", "away")):
        return False
    if not all(isinstance(value.get(k, ""), str) and len(value.get(k, "")) <= 320 for k in ("account", "from", "to")):
        return False
    apps = value.get("apps", [])
    if not isinstance(apps, list) or not all(isinstance(a, str) and a in TELLS for a in apps):
        return False
    try:
        return not value.get("to") or len(recipients(value["to"])) == 1
    except MailError:
        return False


def note_state():
    """For Settings: what's chosen, what there is to choose, and how it went."""
    return {**note_settings(), "accounts": [{"id": a["id"], "email": a["email"], "addresses": addresses(a)} for a in accounts()], "tells": [{"id": k, "name": n, "tells": t} for k, (n, t, _) in TELLS.items()], **state}


def ours(message):
    """Whether a new mail is one of these, come back to your own inbox."""
    first = message["from"][0] if message.get("from") else {}
    return first.get("name") == NAME and (first.get("email") or "").casefold() in {x.casefold() for a in accounts() for x in addresses(a)}


def tell(item):
    """A notification was made: it waits here to be sent, if it's wanted."""
    s = note_settings()
    if not s["on"] or APP_OF.get(item["kind"]) not in s["apps"] or (s["away"] and open_lately()):
        return
    with _something:
        _waiting.append(item)
        del _waiting[:-MOST]
        _something.notify()


def write(items):
    """(its subject, its text)."""
    line = lambda n: f"{n['title']}{': ' if n['body'] else ''}{n['body']}"
    end = "\n\nSent by your adlerOS. Settings, Notifications has what comes by email."
    if len(items) == 1:
        return line(items[0]), f"{items[0]['title']}\n{items[0]['body']}".rstrip() + end
    return f"{len(items)} notifications: {items[0]['title']}", "\n".join(f"{time.strftime('%H:%M', time.localtime(n['time']))}  {line(n)}" for n in items) + end


def send_notes(items):
    s = note_settings()
    have = accounts()
    if not have:
        raise MailError("Mail has no account to send from.", 409)
    a = next((x for x in have if x["id"] == s["account"]), have[0])
    # An alias taken off the account meanwhile: its main address instead.
    own = next((x for x in addresses(a) if x.casefold() == s["from"].casefold()), a["email"])
    subject, text = write(items)
    mail, sender, everyone = compose({**a, "sender": NAME}, {"from": own, "to": s["to"] or a["email"], "subject": " ".join(subject.split())[:200], "text": text}, None)
    mail["Auto-Submitted"] = "auto-generated"  # so no out-of-office answers it
    refused = hand_over(a, sender, everyone, mail.as_bytes())
    if refused:
        raise MailError(f"Not sent. The server refused {', '.join(refused)}.")


def hold(now, failed):
    """Until when what's waiting has to wait: for others to go with it, for
    the hour's emails, or to try again. Danger at home waits for no hour."""
    _sent[:] = [t for t in _sent if now - t < 3600]
    urgent = any(n["kind"] == "home-alarm" for n in _waiting)
    if failed:
        tries, at = failed
        return at + (AGAIN[0] if urgent else AGAIN[tries - 1])
    if len(_sent) >= AN_HOUR and not urgent:
        return _sent[0] + 3600
    return _waiting[0]["time"] + TOGETHER


def sender():
    failed = None  # (tries, when the last was), since one last went
    while True:
        with _something:
            while not _waiting or (left := hold(time.time(), failed) - time.time()) > 0:
                _something.wait(left if _waiting else None)
            items = list(_waiting)
        gone = True
        if note_settings()["on"]:  # not turned off meanwhile
            try:
                send_notes(items)
                _sent.append(time.time())
                state.update(error="", sent=int(time.time()))
            except Exception as e:  # the server's away, say: it's tried again a few times
                state["error"] = str(e) if isinstance(e, MailError) else "It couldn't be sent."
                print(f"notes by email: {e!r}"[:300], flush=True)
                failed = ((failed or (0, 0))[0] + 1, time.time())
                gone = failed[0] > len(AGAIN)
        if gone:
            failed = None
            with _something:
                _waiting[:] = [n for n in _waiting if n not in items]


def start_notes_mail():
    threading.Thread(target=sender, name="notes-mail", daemon=True).start()
