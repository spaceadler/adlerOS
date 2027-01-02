"""A small Synapse for test_chats.py: one person, a few rooms, and only the
parts of Matrix's client API that Chats asks. Places are numbers: "s12" is
after the twelfth event of all."""
import json
import re
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ME, PASSWORD = "@me:test", "right horse"
NOON = 1767265200000  # 2026-01-01, 11:00 UTC


class Synapse:
    def __init__(self):
        self.lock = threading.Condition()
        self.rooms, self.pos, self.tokens, self.txns, self.media = {}, 0, set(), {}, {}
        self.asked, self.sent, self.markers, self.logins = [], [], [], 0
        self.down, self.forget_tokens_before, self.refuse_duplicate, self.lose_answers = False, 0, True, 0
        self.directs, self.rules, self.slow_rooms = {}, {}, set()
        self.odd = []  # broken events, added to whatever is asked about a chat
        self.moved_to = ""  # where a file called "moved" is said to be
        outer = self

        class Handler(Answer):
            synapse = outer
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    # ------------------------------------------------------ what happens in it

    def room(self, room_id, name="", members=(), state=(), tags=()):
        """members: [(user, name)] besides you."""
        with self.lock:
            self.rooms[room_id] = {"events": [], "joined": self.pos + 1, "unread": 0, "tags": list(tags), "touched": 0, "members": [ME, *(m[0] for m in members)]}
        self.say(room_id, "m.room.create", {}, state_key="")
        self.say(room_id, "m.room.member", {"membership": "join", "displayname": "Me"}, state_key=ME)
        for user, shown in members:
            self.say(room_id, "m.room.member", {"membership": "join", "displayname": shown, "avatar_url": f"mxc://test/face{len(shown)}"}, sender=user, state_key=user)
        if name:
            self.say(room_id, "m.room.name", {"name": name}, state_key="")
        for kind, content in state:
            self.say(room_id, kind, content, state_key="")

    def say(self, room_id, kind, content, sender=ME, at=None, **more):
        with self.lock:
            self.pos += 1
            event = {"type": kind, "content": content, "sender": sender, "event_id": f"$e{self.pos}", "origin_server_ts": NOON + self.pos * 1000 if at is None else at, **more}
            self.rooms[room_id]["events"].append((self.pos, event))
            self.lock.notify_all()
            return event["event_id"]

    def text(self, room_id, body, sender=ME, at=None, **content):
        return self.say(room_id, "m.room.message", {"msgtype": "m.text", "body": body, **content}, sender, at)

    def unread(self, room_id, n):
        with self.lock:
            self.pos += 1
            self.rooms[room_id].update(unread=n, touched=self.pos)
            self.lock.notify_all()

    def find(self, room_id, event_id):
        return next(((p, e) for p, e in self.rooms.get(room_id, {"events": []})["events"] if e["event_id"] == event_id), (0, None))

    def redact(self, room_id, event_id):
        with self.lock:
            _, event = self.find(room_id, event_id)
            event["content"] = {}
        self.say(room_id, "m.room.redaction", {"redacts": event_id}, redacts=event_id)

    def leave(self, room_id):
        with self.lock:
            self.pos += 1
            self.rooms[room_id]["left"] = self.pos
            self.lock.notify_all()

    # -------------------------------------------------------- what it answers

    def wanted(self, event, which):
        return "types" not in which or event["type"] in which["types"]

    def bundled(self, room_id, event):
        edits = [e for _, e in self.rooms[room_id]["events"] if e["content"].get("m.relates_to", {}).get("rel_type") == "m.replace" and e["content"]["m.relates_to"]["event_id"] == event["event_id"]]
        return {**event, "unsigned": {"m.relations": {"m.replace": edits[-1]}}} if edits and event["content"] else event

    def people(self, room_id, users):
        return [e for _, e in self.rooms[room_id]["events"] if e["type"] == "m.room.member" and e["state_key"] in users]

    def sync(self, query):
        since, which = int(query.get("since", "s0")[1:]), json.loads(query["filter"])["room"]
        until = time.time() + int(query.get("timeout", 0)) / 1000
        with self.lock:
            while since and self.pos <= since and time.time() < until:
                self.lock.wait(until - time.time())
            join, leave = {}, {}
            for room_id, room in self.rooms.items():
                if room.get("left"):
                    if since and room["left"] > since:
                        leave[room_id] = {}
                    continue
                fresh = room["joined"] > since
                events = [(p, e) for p, e in room["events"] if p > since]
                if not events and room["touched"] <= since and since:
                    continue
                line = [(p, e) for p, e in events if self.wanted(e, which["timeline"])]
                cut = line[-which["timeline"]["limit"]:]
                start = cut[0][0] if cut else self.pos + 1
                heroes = [m for m in room["members"] if m != ME][:5]
                shown = {*heroes, *(e["sender"] for _, e in cut), ME}
                state = [e for p, e in (room["events"] if fresh else events) if p < start and "state_key" in e and self.wanted(e, which["state"]) and (e["type"] != "m.room.member" or e["state_key"] in shown)]
                join[room_id] = {"state": {"events": state}, "timeline": {"events": [*self.odd, *(self.bundled(room_id, e) for _, e in cut), *self.odd], "limited": len(cut) < len(line), "prev_batch": f"s{start - 1}"},
                                 "unread_notifications": {"notification_count": room["unread"], "highlight_count": 0}, "ephemeral": {"events": []},
                                 "account_data": {"events": [{"type": "m.tag", "content": {"tags": {t: {} for t in room["tags"]}}}] if fresh and room["tags"] else []},
                                 **({"summary": {"m.heroes": heroes, "m.joined_member_count": len(room["members"]), "m.invited_member_count": 0}} if fresh else {})}
            return {"next_batch": f"s{self.pos}", "rooms": {"join": join, "leave": leave, "invite": {"!asked:test": {}}}, "account_data": {"events": [{"type": "m.direct", "content": self.directs}, {"type": "m.push_rules", "content": self.rules}] if not since else []}}

    def page(self, room_id, query):
        which, back, limit = json.loads(query["filter"]), query["dir"] == "b", int(query["limit"])
        with self.lock:
            at = int(query["from"][1:]) if "from" in query else self.pos if back else 0
            to = int(query["to"][1:]) if "to" in query else 0
            events = [(p, e) for p, e in self.rooms[room_id]["events"] if (to < p <= at if back else p > at)]
            events = [(p, e) for p, e in events if self.wanted(e, which)]
            events = events[::-1] if back else events
            got = events[:limit]
            out = {"start": f"s{at}", "chunk": [*self.odd, *(self.bundled(room_id, e) for _, e in got), *self.odd], "state": self.people(room_id, {e["sender"] for _, e in got})}
            if len(events) > limit:
                out["end"] = f"s{got[-1][0] - 1 if back else got[-1][0]}"
            return out

    def context(self, room_id, event_id, query):
        half, which = int(query["limit"]) // 2, json.loads(query["filter"])
        pos, event = self.find(room_id, event_id)
        if not event:
            return None
        events = [(p, e) for p, e in self.rooms[room_id]["events"] if self.wanted(e, which)]
        before, after = [x for x in events if x[0] < pos][-half:][::-1], [x for x in events if x[0] > pos][:half]
        return {"event": self.bundled(room_id, event), "events_before": [*(e for _, e in before), *self.odd], "events_after": [*(e for _, e in after), *self.odd],
                "start": f"s{(before[-1][0] if before else pos) - 1}", "end": f"s{after[-1][0] if after else pos}", "state": self.people(room_id, {e["sender"] for _, e in events})}

    def search(self, body):
        ask = body["search_categories"]["room_events"]
        found = [(p, r, e) for r, room in self.rooms.items() for p, e in room["events"] if e["type"] in ask["filter"]["types"] and r in ask["filter"].get("rooms", self.rooms)
                 and ask["search_term"].lower() in str(e["content"].get("body", "")).lower()]
        found.sort(key=lambda x: -x[0])
        return {"search_categories": {"room_events": {"count": len(found), "highlights": [ask["search_term"]], "next_batch": "more", "results": [
            {"rank": 1, "result": {**e, "room_id": r}, "context": {"profile_info": {e["sender"]: {"displayname": "Then " + e["sender"]}}}} for _, r, e in found] + [{"result": e} for e in self.odd]}}}


class Answer(BaseHTTPRequestHandler):
    synapse = None

    def log_message(self, *_):
        pass

    def give(self, code, got, kind="application/json", headers=()):
        data = got if isinstance(got, bytes) else json.dumps(got).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def no(self, code, errcode, **more):
        self.give(code, {"errcode": errcode, "error": "no", **more})

    def do_GET(self):
        self.answer(b"")

    def do_POST(self):
        self.answer(self.rfile.read(int(self.headers.get("Content-Length") or 0)))

    do_PUT = do_POST

    def answer(self, data):
        s, url = self.synapse, urllib.parse.urlsplit(self.path)
        query = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
        path = url.path.removeprefix("/_matrix/")
        s.asked.append((self.command, path, query))
        if s.down:
            return self.give(502, b"<h1>Bad gateway</h1>", "text/html")
        if path == "client/v3/login":
            b = json.loads(data)
            if b["identifier"] != {"type": "m.id.user", "user": "me"} or b["password"] != PASSWORD:
                return self.no(403, "M_FORBIDDEN")
            s.logins += 1
            token = f"token{s.logins}"
            s.tokens.add(token)
            return self.give(200, {"user_id": ME, "access_token": token, "device_id": f"D{s.logins}"})
        token = (self.headers.get("Authorization") or "").removeprefix("Bearer ")
        if token not in s.tokens:
            return self.no(401, "M_UNKNOWN_TOKEN")
        if path == "client/v3/logout":
            s.tokens.discard(token)
            return self.give(200, {})
        if path == "client/v3/sync":
            if "since" in query and int(query["since"][1:]) < s.forget_tokens_before:
                return self.no(400, "M_UNKNOWN")
            return self.give(200, s.sync(query))
        if path == "client/v3/search":
            return self.give(200, s.search(json.loads(data)))
        if path == "media/v3/upload":
            media_id = f"up{len(s.media)}"
            s.media[media_id] = (self.headers["Content-Type"], data, query.get("filename"))
            return self.give(200, {"content_uri": f"mxc://test/{media_id}"})
        m = re.fullmatch(r"client/v1/media/(download|thumbnail)/test/([^/]+)", path)
        if m:
            if m[2] == "moved":
                return self.give(307, b"", "text/plain", [("Location", s.moved_to)])
            if m[2] not in s.media:
                return self.no(404, "M_NOT_FOUND")
            kind, body, name = s.media[m[2]]
            return self.give(200, body, kind, [("Content-Disposition", f"inline; filename={name}" if name.isascii() else f"inline; filename*=utf-8''{urllib.parse.quote(name)}")])
        m = re.fullmatch(r"client/v3/rooms/([^/]+)/(.+)", path)
        room_id, rest = (urllib.parse.unquote(m[1]), m[2].split("/")) if m else ("", [""])
        if room_id not in s.rooms:
            return self.no(403, "M_FORBIDDEN")
        if rest[0] == "messages":
            return self.no(500, "M_UNKNOWN") if room_id in s.slow_rooms else self.give(200, s.page(room_id, query))
        if rest[0] in ("context", "event"):
            event_id = urllib.parse.unquote(rest[1])
            got = s.context(room_id, event_id, query) if rest[0] == "context" else s.find(room_id, event_id)[1]
            return self.give(200, got) if got else self.no(404, "M_NOT_FOUND")
        if rest[0] == "read_markers":
            s.markers.append((room_id, json.loads(data)))
            s.unread(room_id, 0)
            return self.give(200, {})
        if rest[0] == "send":
            _, kind, txn = rest
            content = json.loads(data)
            key = (token, room_id, kind, txn)
            if key not in s.txns:
                if kind == "m.reaction" and any(e["type"] == kind and e["content"] == content and e["sender"] == ME for _, e in s.rooms[room_id]["events"]):
                    return self.no(400, "M_DUPLICATE_ANNOTATION")
                s.txns[key] = s.say(room_id, kind, content)
                s.sent.append((room_id, kind, content))
            if s.lose_answers:
                s.lose_answers -= 1
                return self.close_connection
            return self.give(200, {"event_id": s.txns[key]})
        return self.no(404, "M_UNRECOGNIZED")
