"""What a Matrix room is to Chats: its name and picture, the app behind it, one
person or a group, an old chat brought in or a live one, and its last message.
All of it only in memory, made again from Synapse at each start."""
import re

from features.chats_api import MEDIA

# The apps mautrix has a bridge for, as their ids start.
APPS = ("whatsapp", "instagram", "telegram", "signal", "discord", "messenger", "facebook", "slack", "gmessages", "googlechat", "twitter", "bluesky",
        "linkedin", "imessage", "gvoice")
GHOST = re.compile(rf"@_?({'|'.join(APPS)})_.+:.+")
BOT = re.compile(rf"@_?({'|'.join(APPS)})bot:.+")
BRIDGES = ("m.bridge", "uk.half-shot.bridge")
STATE = ("m.room.create", "m.room.name", "m.room.avatar", "m.room.canonical_alias", "m.room.member", "m.room.encryption", "m.room.tombstone", *BRIDGES)
# An old chat brought in: a tag that says so, or its name does, in brackets or after a dash.
OLD_TAG = re.compile(r"archive|import", re.I)
OLD_NAME = re.compile(r"[(\[][^)\]]*\b(archived?|import(ed)?|beeper)\b[^)\]]*[)\]]\s*$|^(archived?|imported)\s*[:|\u2013\u2014-]|[:|\u2013\u2014-]\s*(archived?|imported)\s*$", re.I)
KINDS = {"m.text": "text", "m.emote": "emote", "m.notice": "notice", "m.image": "image", "m.video": "video", "m.audio": "audio", "m.file": "file", "m.location": "location"}


def words(value, most=500):
    return value.strip()[:most] if isinstance(value, str) else ""


def media_ref(uri):
    """mxc://server/id as server/id, what /api/chats/media/ takes, or ""."""
    ref = uri[6:] if isinstance(uri, str) and uri.startswith("mxc://") else ""
    return ref if MEDIA.fullmatch(ref) else ""


def relation(content):
    got = content.get("m.relates_to")
    return got if isinstance(got, dict) else {}


def content_of(event):
    got = event.get("content")
    return got if isinstance(got, dict) else {}


def is_message(event):
    """Something somebody said: not an edit, not a deleted one."""
    c = content_of(event)
    return bool("state_key" not in event and (event.get("type") == "m.sticker" and c.get("url") or event.get("type") == "m.room.message" and c.get("msgtype"))
                and relation(c).get("rel_type") != "m.replace")


def said(content, sticker=False):
    """(kind, text) of a message. A file's text is what was written under it."""
    kind = "sticker" if sticker else KINDS.get(content.get("msgtype"), "other")
    text = content.get("body") if isinstance(content.get("body"), str) else ""
    if kind in ("image", "video", "audio", "file"):
        name = content.get("filename")
        text = text if isinstance(name, str) and name != text else ""
    reply = relation(content).get("m.in_reply_to")
    if reply and text.startswith("> <"):  # older apps repeat what they answer
        lines = text.split("\n")
        while lines and lines[0].startswith("> "):
            lines.pop(0)
        text = "\n".join(lines).lstrip("\n")
    return kind, text


class Room:
    def __init__(self, room_id):
        self.id, self.state, self.members, self.heroes = room_id, {}, {}, []
        self.joined = self.unread = self.mentions = 0
        self.tags, self.last, self.bridge = (), None, {}

    def note(self, event):
        """One event of its state."""
        kind, c = event.get("type"), content_of(event)
        if kind == "m.room.member":
            who = event.get("state_key")
            if isinstance(who, str):
                self.members[who] = (words(c.get("displayname"), 200), media_ref(c.get("avatar_url")))
        elif kind in BRIDGES:
            if c.get("protocol") or not self.bridge:
                self.bridge = c
        elif kind in STATE and event.get("state_key") == "":
            self.state[kind] = c

    def summary(self, s):
        """Synapse only sends what changed of it."""
        if isinstance(s.get("m.heroes"), list):
            self.heroes = [h for h in s["m.heroes"] if isinstance(h, str)]
        if "m.joined_member_count" in s or "m.invited_member_count" in s:
            self.joined = (s.get("m.joined_member_count") or 0) + (s.get("m.invited_member_count") or 0)

    def got(self, kind, field):
        return self.state.get(kind, {}).get(field)

    def hidden(self, joined):
        """A space holds rooms and no messages; a room that moved on is where it went."""
        return self.got("m.room.create", "type") == "m.space" or self.got("m.room.tombstone", "replacement_room") in joined

    def encrypted(self):
        return "m.room.encryption" in self.state

    def is_bot(self, user):
        return bool(BOT.fullmatch(user)) or user == self.bridge.get("bridgebot")

    def others(self):
        return [h for h in self.heroes if not self.is_bot(h)]

    def bot(self):
        """The chat with a bridge itself, where it's linked: help, login."""
        return not self.bridge and bool(self.heroes) and not self.others()

    def app(self):
        """whatsapp, or "" for a chat of Matrix's own."""
        protocol = self.bridge.get("protocol")
        name = words(protocol.get("id") if isinstance(protocol, dict) else "", 60).lower()
        if name:
            return next((a for a in APPS if name.startswith(a)), re.sub(r"[^a-z0-9-]", "", name))
        found = (GHOST.fullmatch(h) or BOT.fullmatch(h) for h in (*self.heroes, *self.members))
        return next((m[1] for m in found if m), "")

    def direct(self, directs):
        kind = self.bridge.get("com.beeper.room_type.v2") or self.bridge.get("com.beeper.room_type")
        if kind:
            return kind == "dm"
        if self.id in directs:
            return True
        # Heroes are at most five, so one alone is everybody.
        return len(self.others()) == 1 and not (self.bridge and self.got("m.room.name", "name"))

    def name_of(self, user):
        return self.members.get(user, ("", ""))[0] or user[1:].split(":")[0]

    def name(self):
        given = words(self.got("m.room.name", "name")) or words(self.got("m.room.canonical_alias", "alias"))
        if given:
            return given
        who = self.others() or self.heroes
        names = ", ".join(self.name_of(h) for h in who)
        more = self.joined - 1 - len(self.heroes)
        return f"{names} and {more} more" if names and more > 0 else names or "Empty chat"

    def picture(self, directs):
        own, who = media_ref(self.got("m.room.avatar", "url")), self.others()
        return own or (self.members.get(who[0], ("", ""))[1] if who and self.direct(directs) else "")

    def old(self):
        return any(OLD_TAG.search(t) for t in self.tags) or bool(OLD_NAME.search(words(self.got("m.room.name", "name"))))

    def saw(self, event, me):
        """A message or an edit of the last one. An older one than the last changes nothing."""
        c, at = content_of(event), event.get("origin_server_ts") or 0
        if is_message(event):
            if not self.last or at >= self.last["time"]:
                kind, text = said(c, event["type"] == "m.sticker")
                self.last = {"id": event.get("event_id"), "kind": kind, "text": text[:300], "sender": event.get("sender") or "", "mine": event.get("sender") == me, "time": at}
        elif self.last and relation(c).get("rel_type") == "m.replace" and relation(c).get("event_id") == self.last["id"] and event.get("sender") == self.last["sender"]:
            new = c.get("m.new_content")
            if isinstance(new, dict):
                self.last["text"] = said(new)[1][:300]

    def shown(self, directs):
        last = None if self.encrypted() or not self.last else {**self.last, "name": self.name_of(self.last["sender"])}
        return {"id": self.id, "name": self.name(), "picture": self.picture(directs), "app": self.app(), "direct": self.direct(directs), "bot": self.bot(),
                "encrypted": self.encrypted(), "unread": self.unread, "mentions": self.mentions, "last": last}
