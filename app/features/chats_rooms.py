"""What a Matrix room is to Chats: its name and picture, the app behind it, one
person or a group, an old chat brought in or a live one, and its last message.
All of it only in memory, made again from Synapse at each start."""
import re

from features.chats_clean import USER, as_count, as_dict, media_ref, plain, relation, reply_to, text

# The apps mautrix has a bridge for, as their ids start.
APPS = ("whatsapp", "instagram", "telegram", "signal", "discord", "messenger", "facebook", "slack", "gmessages", "googlechat", "twitter", "bluesky",
        "linkedin", "imessage", "gvoice")
GHOST = re.compile(rf"@_?({'|'.join(APPS)})_.+:.+")
BOT = re.compile(rf"@_?({'|'.join(APPS)})bot:.+")
BRIDGES = ("m.bridge", "uk.half-shot.bridge")
STATE = ("m.room.create", "m.room.name", "m.room.avatar", "m.room.canonical_alias", "m.room.member", "m.room.encryption", "m.room.tombstone", *BRIDGES)
# An old chat brought in: a tag that says so, or its name does, in brackets or
# after a dash. The name counts only where no bridge is: there others give it.
OLD_TAG = re.compile(r"archive|import", re.I)
OLD_NAME = re.compile(r"[(\[][^()\[\]]*\b(archived?|import(ed)?|beeper)\b[^()\[\]]*[)\]]$|^(archived?|imported)\s*[:|\u2013\u2014-]|[:|\u2013\u2014-]\s*(archived?|imported)$", re.I)
KINDS = {"m.text": "text", "m.emote": "emote", "m.notice": "notice", "m.image": "image", "m.video": "video", "m.audio": "audio", "m.file": "file", "m.location": "location"}


# mautrix takes a message that starts with the bridge's own word (!wa, !tg) for a
# command in every chat, also under the lines an older app quotes.
COMMAND = re.compile(r"^[^\S\n]*![A-Za-z]", re.M)


def is_message(event):
    """Something somebody said: not an edit, not a deleted one."""
    c, kind = event["content"], event["type"]
    return ("state_key" not in event and relation(c)[0] != "m.replace"
            and (kind == "m.sticker" and bool(c.get("url")) or kind == "m.room.message" and isinstance(c.get("msgtype"), str)))


def said(content, sticker=False):
    """(kind, text) of a message: its plain text, never the HTML beside it. A
    file's text is what was written under it."""
    kind = content.get("msgtype")
    kind, body = "sticker" if sticker else KINDS.get(kind, "other") if isinstance(kind, str) else "other", text(content.get("body"))
    if kind in ("image", "video", "audio", "file"):
        name = content.get("filename")
        body = body if isinstance(name, str) and text(name) != body else ""
    if body.startswith("> <") and reply_to(content):  # older apps repeat what they answer
        body = re.sub(r"\A(> [^\n]*(\n|\Z))+\n*", "", body)
    return kind, body


def new_content(edit, event):
    """What an edit made of a message, if whoever wrote it made the edit."""
    if edit and edit["sender"] == event["sender"] and edit["type"] == event["type"] and isinstance(edit["content"].get("m.new_content"), dict):
        return {**edit["content"]["m.new_content"], "m.relates_to": event["content"].get("m.relates_to")}
    return None


def person(content):
    """(name, picture) of a member or a profile."""
    return plain(content.get("displayname")), media_ref(content.get("avatar_url"))


class Room:
    def __init__(self, room_id, bots=frozenset()):
        """bots: the bridges' own users, as the other chats name them."""
        self.id, self.state, self.members, self.heroes = room_id, {}, {}, []
        self.joined = self.unread = self.mentions = 0
        self.tags, self.last, self.bridge, self.bots = (), None, {}, bots

    def note(self, event):
        """One event of its state."""
        kind, c = event["type"], event["content"]
        if kind == "m.room.member":
            self.members[event.get("state_key")] = person(c)
        elif kind in BRIDGES:
            if c.get("protocol") or not self.bridge:
                self.bridge = c
            return c["bridgebot"] if c.get("bridgebot") == event["sender"] else None
        elif kind in STATE and event.get("state_key") == "":
            self.state[kind] = c

    def summary(self, s):
        """Synapse only sends what changed of it."""
        if isinstance(s.get("m.heroes"), list):
            self.heroes = [h for h in s["m.heroes"] if isinstance(h, str) and USER.fullmatch(h)]
        if "m.joined_member_count" in s or "m.invited_member_count" in s:
            self.joined = as_count(s.get("m.joined_member_count")) + as_count(s.get("m.invited_member_count"))

    def got(self, kind, field):
        return self.state.get(kind, {}).get(field)

    def hidden(self, joined):
        """A space holds rooms and no messages; a room that moved on is where it went."""
        on = self.got("m.room.tombstone", "replacement_room")
        return self.got("m.room.create", "type") == "m.space" or isinstance(on, str) and on in joined

    def encrypted(self):
        return "m.room.encryption" in self.state

    def is_bot(self, user):
        return bool(BOT.fullmatch(user)) or user in self.bots or user == self.bridge.get("bridgebot")

    def others(self):
        return [h for h in self.heroes if not self.is_bot(h)]

    def bot(self):
        """The chat with a bridge itself, where it's linked: help, login."""
        return not self.bridge and not self.others() and any(self.is_bot(u) for u in (*self.heroes, *self.members))

    def app(self):
        """whatsapp, or "" for a chat of Matrix's own."""
        name = plain(as_dict(self.bridge.get("protocol")).get("id"), 60).lower()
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
        return len(self.others()) == 1 and not (self.bridge and plain(self.got("m.room.name", "name")))

    def name_of(self, user):
        return self.members.get(user, ("", ""))[0] or user[1:].split(":")[0]

    def name(self):
        given = plain(self.got("m.room.name", "name")) or plain(self.got("m.room.canonical_alias", "alias"))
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
        return any(OLD_TAG.search(t) for t in self.tags) or not self.bridge and bool(OLD_NAME.search(plain(self.got("m.room.name", "name"))))

    def saw(self, event, me):
        """A message or an edit of the last one. An older one than the last changes nothing."""
        c, at = event["content"], event["origin_server_ts"]
        if is_message(event):
            if not self.last or at >= self.last["time"]:
                c = (new_content(event.get("edit"), event) or c)
                kind, what = said(c, event["type"] == "m.sticker")
                self.last = {"id": event["event_id"], "kind": kind, "text": what[:300], "sender": event["sender"], "mine": event["sender"] == me, "time": at}
        elif self.last and relation(c)[:2] == ("m.replace", self.last["id"]) and event["sender"] == self.last["sender"] and isinstance(c.get("m.new_content"), dict):
            self.last["text"] = said(c["m.new_content"])[1][:300]

    def shown(self, directs):
        last = None if self.encrypted() or not self.last else {**self.last, "name": self.name_of(self.last["sender"])}
        return {"id": self.id, "name": self.name(), "picture": self.picture(directs), "app": self.app(), "direct": self.direct(directs), "bot": self.bot(),
                "encrypted": self.encrypted(), "unread": self.unread, "mentions": self.mentions, "last": last}
