"""New messages in Chats, as notifications (alerts.py): in which chat and from
whom. What they say only if you turned that on in Chats, since notifications
can go out by email.

Synapse counts as unread what your bridges and Element didn't mute, so a muted
chat has nothing to tell. A chat that keeps going is told about once in a few
minutes, until you read it."""
import time

from features import chats_api, chats_sync, metrics
from features.chats_clean import plain
from features.notifications import notify

QUIET = 300  # seconds before the same unread chat is told about again
BEFORE = 600  # what came this long before adlerOS started still counts
SEVERAL = 3  # more chats than this at once are told together

EVENING = 18, 21  # when it's told who's waiting, if you want that

_since = time.time() - BEFORE
_told = {}  # chat -> (the message, when)


def waiting():
    """[what's in the list] of the chats with something new in them from somebody else."""
    out = chats_sync.unread_chats()
    for room in [r for r in _told if r not in {c["id"] for c in out}]:
        del _told[room]  # read since
    return [c for c in out if c["last"]["time"] > _since * 1000
            and (c["id"] not in _told or _told[c["id"]][0] != c["last"]["id"] and time.time() - _told[c["id"]][1] >= QUIET)]


def words(c, text):
    """(title, body) for one chat."""
    title, last = f"{c['name']} ({c['app_name']})" if c["app_name"] else c["name"], c["last"]
    if text and (last["text"] or last["kind"] not in ("text", "emote", "notice")):
        said = plain(last["text"], 200) or KINDS.get(last["kind"], "A message")
        return title, said if c["direct"] else f"{last['name']}: {said}"
    many = f"{c['unread']} new messages" if c["unread"] > 1 else "A new message"
    return title, many if c["direct"] else f"{many}, {'the last ' if c['unread'] > 1 else ''}from {last['name']}"


KINDS = {"image": "A photo", "video": "A video", "audio": "A recording", "file": "A file", "sticker": "A sticker", "location": "A place"}


def tell_waiting(once, at):
    """Once in an evening, and of each message once."""
    from features import chats_people  # here, since what it's made of has alerts.py in it
    some = chats_people.waiting() if metrics.on("waiting") else []
    if not some or not once(f"chats waiting {at.date()}"):
        return
    some = [w for w in some if once(f"chats waits {w['room']} {w['message']}")]
    if some:
        names = [w["name"] for w in some]
        notify("chats", "Somebody is waiting for your answer" if len(names) == 1 else f"{len(names)} people are waiting for your answer", ", ".join(names[:4]) + (f" and {len(names) - 4} more" if len(names) > 4 else ""), "app:chats")


def check_chats(once, at=None):
    """once: alerts.py's, so a restart doesn't tell the same message again. at:
    the time where you are."""
    conn = chats_api.matrix()
    if not conn:
        return
    if at and conn.get("tell_waiting") is True and EVENING[0] <= at.hour < EVENING[1]:
        tell_waiting(once, at)
    new = []
    for c in waiting():
        _told[c["id"]] = c["last"]["id"], time.time()
        if once(f"chats {c['id']} {c['last']['id']}"):
            new.append(c)
    if len(new) > SEVERAL:
        names = [c["name"] for c in new]
        return notify("chats", f"New messages in {len(new)} chats", ", ".join(names[:4]) + (f" and {len(names) - 4} more" if len(names) > 4 else ""), "app:chats")
    for c in new:
        notify("chats", *words(c, conn.get("tell_text") is True), "app:chats")
