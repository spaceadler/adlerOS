"""Everything in a chat is written by somebody else: a name, a file's name, a
caption, the message and the event around it. This is where it's made safe to
pass on: events of the right shape only, names without characters that can't be
seen or turn the text around, and plain text, never HTML."""
import re
import time
import unicodedata

SERVER = r"[A-Za-z0-9\[][A-Za-z0-9.:\[\]-]{0,254}"
ROOM = re.compile(rf"![A-Za-z0-9._~=+/-]{{1,200}}(:{SERVER})?")  # since version 12 a room's id names no server
EVENT = re.compile(rf"\$[A-Za-z0-9._~=+/-]{{1,200}}(:{SERVER})?")
USER = re.compile(rf"@[!-9;-~]{{1,250}}:{SERVER}")
MEDIA = re.compile(rf"({SERVER})/([A-Za-z0-9_-]{{1,255}})")
MIME = re.compile(r"[a-z]+/[a-z0-9][a-z0-9.+-]{0,100}")
GEO = re.compile(r"geo:-?\d{1,3}(\.\d{1,12})?,-?\d{1,3}(\.\d{1,12})?")
TEXT_MOST, DAY = 65536, 86400000  # letters of a message (Matrix stops at 64 KB), a day in milliseconds
# Letters and marks that show nothing: Hangul's fillers, an empty Braille cell, joiners.
EMPTY = frozenset("\u115f\u1160\u3164\uffa0\u2800\u034f\u17b4\u17b5\u180b\u180c\u180d\u180e\u180f")
JOINERS = "\u200c\u200d"  # Persian and some emoji are written with these
OVERRIDES = dict.fromkeys(map(ord, "\u202d\u202e"))


def seen(c):
    """Whether a character shows, or is an ordinary space."""
    return c == " " or c not in EMPTY and unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") and not "\ufe00" <= c <= "\ufe0e" and not "\U000e0100" <= c <= "\U000e01ef"


def plain(value, most=200):
    """A name on one line, of characters that can be seen, or ""."""
    if not isinstance(value, str):
        return ""
    given, out = re.sub(r"\s+", " ", value[:most * 4]), []
    for i, c in enumerate(given):
        if seen(c):
            out.append(c)
        elif c in JOINERS and out and ord(out[-1]) > 127 and i + 1 < len(given) and ord(given[i + 1]) > 127 and seen(given[i + 1]):
            out.append(c)
    return re.sub(" +", " ", "".join(out)).strip()[:most].rstrip(" " + JOINERS)


def safe_name(value):
    """A file's name that is only a name: no folders, nothing hidden, no quotes."""
    name = re.sub(r'[/\\:*?"<>|]', "_", plain(value, 1000)).lstrip(". ")
    stem, dot, end = name.rpartition(".")
    if dot and len(end) <= 10:
        return f"{stem[:150]}.{end}" if stem else name
    return name[:150]


def text(value):
    """What somebody wrote, as text: its lines stay, control characters and what turns it around don't."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]", "", value[:TEXT_MOST].replace("\r\n", "\n")).translate(OVERRIDES)


def as_dict(value):
    return value if isinstance(value, dict) else {}


def as_list(value):
    return value if isinstance(value, list) else []


def as_count(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 2 ** 31 else 0


def media_ref(uri):
    """mxc://server/id as server/id, what /api/chats/media/ takes, or ""."""
    ref = uri[6:] if isinstance(uri, str) and uri.startswith("mxc://") else ""
    return ref if MEDIA.fullmatch(ref) else ""


def relation(content):
    """(how, the event, the reaction) of what a message is to another one; "" for what it isn't."""
    got = as_dict(content.get("m.relates_to"))
    how, to, key = got.get("rel_type"), got.get("event_id"), got.get("key")
    return how if isinstance(how, str) else "", to if isinstance(to, str) and EVENT.fullmatch(to) else "", plain(key, 64)


def reply_to(content):
    """The message it answers, or "". In a thread every message names one only for older apps."""
    got = as_dict(content.get("m.relates_to"))
    to = as_dict(got.get("m.in_reply_to")).get("event_id")
    return to if isinstance(to, str) and EVENT.fullmatch(to) and got.get("is_falling_back") is not True else ""


def events(given):
    """Those of the right shape, with only the fields that are used. A time
    that can't be (before 1970, or to come) is 0."""
    out, soon = [], int(time.time() * 1000) + DAY
    for e in as_list(given):
        if not isinstance(e, dict):
            continue
        kind, sender, event_id, at = e.get("type"), e.get("sender"), e.get("event_id"), e.get("origin_server_ts")
        if not (isinstance(kind, str) and isinstance(sender, str) and USER.fullmatch(sender) and isinstance(event_id, str) and EVENT.fullmatch(event_id)):
            continue
        one = {"type": kind, "sender": sender, "event_id": event_id, "content": as_dict(e.get("content")),
               "origin_server_ts": at if isinstance(at, int) and not isinstance(at, bool) and 0 <= at < soon else 0}
        if "state_key" in e:
            one["state_key"] = e["state_key"] if isinstance(e["state_key"], str) else ""
        if isinstance(e.get("redacts"), str):
            one["redacts"] = e["redacts"]
        if isinstance(e.get("room_id"), str) and ROOM.fullmatch(e["room_id"]):
            one["room_id"] = e["room_id"]
        edit = as_dict(as_dict(e.get("unsigned")).get("m.relations")).get("m.replace")
        if isinstance(edit, dict) and edit is not e:
            edit = {k: v for k, v in edit.items() if k != "unsigned"}  # an edit has no edits
            one["edit"] = next(iter(events([edit])), None)
        out.append(one)
    return out
