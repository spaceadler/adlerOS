"""Chats against a small Synapse (chats_synapse.py), asked as the page asks it:
over HTTP, logged in. Alone: python3 -m unittest discover -s tests/server -p 'test_chats*.py'"""
import http.client
import json
import os
import pathlib
import sqlite3
import stat
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "app"), str(HERE)]
os.environ.setdefault("OS_DATA", tempfile.mkdtemp(prefix="chats-"))
os.environ.setdefault("OS_PASSWORD", "test-password")
os.environ.setdefault("OS_SESSION_SECRET", "test-secret")

import routes  # noqa: E402,F401
from chats_synapse import ME, NOON, PASSWORD, Synapse  # noqa: E402
from core.auth import new_session  # noqa: E402
from core.config import COOKIE, DATA  # noqa: E402
from features import chats, chats_alerts, chats_api, chats_rooms, chats_sync, notes_mail, notifications  # noqa: E402
from web.handler import Request  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402

ANN, BOB, WABOT = "@whatsapp_491:test", "@whatsapp_492:test", "@whatsappbot:test"
OLD_ANN, OLD_BOB = "@archive_0123456789abcdef:test", "@archive_fedcba9876543210:test"  # as the import makes them
DM, GROUP, OLD, BOT, SECRET, SPACE = "!ann:test", "!group:test", "!old:test", "!bot:test", "!secret:test", "!space:test"


def bridge(kind, protocol="whatsapp"):
    return "m.bridge", {"bridgebot": WABOT, "protocol": {"id": protocol, "displayname": protocol.title()}, "channel": {"id": "1"}, **({"com.beeper.room_type.v2": kind} if kind else {})}


IMPORTED = "m.room.topic", {"topic": "Imported from Beeper: WhatsApp, until 2026-12-01. Nothing new comes in here."}


class Quiet(Request):
    def log_message(self, *_):
        pass


class ChatsCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        DATA.mkdir(parents=True, exist_ok=True)
        cls.home = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
        cls.home.daemon_threads = True
        threading.Thread(target=cls.home.serve_forever, daemon=True).start()
        cls.cookie = f"{COOKIE}={new_session(None)}"
        cls.was = chats_sync.WAIT, chats_sync.RETRY, chats_sync.PAUSE, chats_sync.PAGE, chats_sync.REST
        chats_sync.WAIT, chats_sync.RETRY, chats_sync.PAUSE, chats_sync.PAGE, chats_sync.REST = 1, 0.05, 0, 7, 0.1

    @classmethod
    def tearDownClass(cls):
        cls.home.shutdown()
        cls.home.server_close()
        chats_sync.WAIT, chats_sync.RETRY, chats_sync.PAUSE, chats_sync.PAGE, chats_sync.REST = cls.was

    def setUp(self):
        self.forget()
        s = self.s = Synapse()
        s.room(DM, members=[(ANN, "Ann"), (WABOT, "WhatsApp bridge")], state=[bridge("dm")])
        s.room(GROUP, "Climbing", [(ANN, "Ann"), (BOB, "Bob"), (WABOT, "WhatsApp bridge")], state=[bridge(""), ("m.room.avatar", {"url": "mxc://test/rope"})])
        s.room(OLD, "Hut trip (WhatsApp)", [(OLD_ANN, "Ann"), (OLD_BOB, "Bob")], state=[IMPORTED], tags=["m.lowpriority"])
        s.room(BOT, members=[(WABOT, "WhatsApp bridge")])
        s.room(SECRET, "Secret", [("@eve:test", "Eve")], state=[("m.room.encryption", {"algorithm": "m.megolm.v1.aes-sha2"})])
        s.room(SPACE, "All", [(WABOT, "WhatsApp bridge")])
        s.rooms[SPACE]["events"][0][1]["content"]["type"] = "m.space"
        self.hello = s.text(DM, "hello", ANN)
        s.text(DM, "hi Ann")
        s.text(OLD, "see you there", OLD_BOB, at=NOON - 400 * 86400000)
        s.text(BOT, "login")
        s.say(SECRET, "m.room.encrypted", {"ciphertext": "x"}, "@eve:test")

    def tearDown(self):
        self.forget()
        self.s.server.shutdown()
        self.s.server.server_close()

    def forget(self):
        old = chats_sync._chats
        chats_api.FILE.unlink(missing_ok=True)
        chats_sync.start_chats()
        self.assertTrue(old is None or old.stop.is_set())
        (DATA / "chats.db").unlink(missing_ok=True)

    # -------------------------------------------------------------- helpers

    def ask(self, method, path, body=None, headers=None, **query):
        c = http.client.HTTPConnection("127.0.0.1", self.home.server_port, timeout=40)
        data = body if isinstance(body, bytes) else None if body is None else json.dumps(body).encode()
        c.request(method, f"/api/chats/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else ""), data,
                  {"Cookie": self.cookie, **({"Content-Type": "application/json"} if isinstance(body, dict) else {}), **(headers or {})})
        r = c.getresponse()
        got = r.read()
        c.close()
        self.headers = r.headers
        return r.status, json.loads(got) if r.headers.get_content_type() == "application/json" and not path.startswith("media/") else got

    def good(self, *args, **more):
        code, got = self.ask(*args, **more)
        self.assertEqual(code, 200, got)
        return got

    def connect(self):
        self.good("POST", "connect", {"user": "me", "password": PASSWORD, "url": self.s.url + "/"})
        self.until(lambda: self.good("GET", "status")["ready"])

    def until(self, true, seconds=15):
        end = time.time() + seconds
        while time.time() < end:
            if got := true():
                return got
            time.sleep(0.03)
        self.fail("it never happened")

    def entry(self, room, where="chats"):
        return next((c for c in self.good("GET", "list")[where] if c["id"] == room), None)

    def rows(self, sql, *args):
        db = sqlite3.connect(DATA / "chats.db")
        try:
            return db.execute(sql, args).fetchall()
        except sqlite3.OperationalError:
            return []
        finally:
            db.close()

    def counted(self, room):
        return dict(self.rows("SELECT sender, SUM(n) FROM days WHERE room = ? GROUP BY sender", room))

    def settled(self):
        """The past is all counted."""
        self.until(lambda: self.rows("SELECT 1 FROM here WHERE key = 'next'") and not self.rows("SELECT 1 FROM gaps"))

    def listed(self, room=DM, **more):
        return self.good("GET", "messages", room=room, **more)


class Login(ChatsCase):
    def test_not_connected(self):
        self.assertEqual(self.good("GET", "status")["connected"], False)
        for path, more in (("list", {}), ("news", {}), ("messages", {"room": DM}), ("search", {"q": "x"}), ("media/test/up0", {})):
            self.assertEqual(self.ask("GET", path, **more)[0], 409, path)
        self.assertIsNone(chats_sync._chats)
        self.assertEqual(self.s.asked, [])

    def test_only_the_token_is_kept(self):
        self.connect()
        kept = (DATA / "matrix.json").read_text()
        self.assertEqual(json.loads(kept), {"url": self.s.url, "token": "token1", "user": ME, "device": "D1"})
        self.assertNotIn(PASSWORD, kept)
        self.assertEqual(stat.S_IMODE((DATA / "matrix.json").stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE((DATA / "chats.db").stat().st_mode), 0o600)
        self.assertNotIn("token1", json.dumps(self.good("GET", "status")))

    def test_wrong_password_keeps_the_login_there_was(self):
        self.connect()
        code, got = self.ask("POST", "connect", {"user": "me", "password": "wrong", "url": self.s.url})
        self.assertEqual((code, got["error"]), (400, "Matrix refused that name or password."))
        self.assertTrue(self.good("GET", "status")["connected"])

    def test_bad_addresses(self):
        for url, code in (("ftp://x", 400), ("http://a b", 400), ("http://127.0.0.1:1", 502), (f"http://127.0.0.1:{self.home.server_port}", 400)):
            self.assertEqual(self.ask("POST", "connect", {"user": "me", "password": "x", "url": url})[0], code, url)
        self.assertFalse((DATA / "matrix.json").exists())

    def test_disconnect_logs_the_token_out(self):
        self.connect()
        self.assertFalse(self.good("POST", "disconnect")["connected"])
        self.assertEqual(self.s.tokens, set())
        self.assertFalse((DATA / "matrix.json").exists())
        self.assertEqual(self.ask("GET", "list")[0], 409)
        asked = len(self.s.asked)
        time.sleep(0.5)
        self.assertEqual(len(self.s.asked), asked)

    def test_a_new_login_ends_the_old_token(self):
        self.connect()
        self.connect()
        self.assertEqual(self.s.tokens, {"token2"})

    def test_a_token_synapse_no_longer_takes(self):
        self.connect()
        self.s.tokens.clear()
        self.until(lambda: self.good("GET", "status")["error"] == "refused")
        asked = len(self.s.asked)
        time.sleep(0.4)
        self.assertEqual(len(self.s.asked), asked)
        self.connect()
        self.assertEqual(self.good("GET", "status")["error"], "")

    def test_needs_adleros_login(self):
        self.cookie = ""
        for path in ("status", "list", "messages", "media/test/up0"):
            self.assertEqual(self.ask("GET", path)[0], 401)


class List(ChatsCase):
    def test_the_list(self):
        self.connect()
        got = self.until(lambda: (g := self.good("GET", "list")) and all(c["last"] for c in g["chats"] if c["id"] in (DM, BOT)) and g)
        self.assertEqual({c["id"] for c in got["chats"]}, {DM, GROUP, BOT, SECRET})
        self.assertEqual([c["id"] for c in got["archive"]], [OLD])
        self.assertEqual(got["invites"], 1)
        dm = self.entry(DM)
        self.assertEqual((dm["name"], dm["picture"], dm["app"], dm["direct"], dm["bot"]), ("Ann", "test/face3", "whatsapp", True, False))
        self.assertEqual((dm["last"]["text"], dm["last"]["mine"], dm["last"]["name"]), ("hi Ann", True, "Me"))
        group = self.entry(GROUP)
        self.assertEqual((group["name"], group["picture"], group["app"], group["direct"], group["last"]), ("Climbing", "test/rope", "whatsapp", False, None))
        old = self.entry(OLD, "archive")
        self.assertEqual((old["name"], old["app"], old["direct"], old["last"]["name"]), ("Hut trip", "whatsapp", False, "Bob"))
        self.assertTrue(self.entry(BOT)["bot"])
        secret = self.entry(SECRET)
        self.assertEqual((secret["encrypted"], secret["last"], secret["app"]), (True, None, ""))

    def test_new_message_comes_by_itself(self):
        self.connect()
        at = self.good("GET", "list")["at"]
        threading.Timer(0.3, lambda: (self.s.unread(GROUP, 2), self.s.text(GROUP, "who's in?", BOB))).start()
        got = self.until(lambda: GROUP in (n := self.good("GET", "news", after=at, wait=5))["rooms"] and n)
        self.assertFalse(got["reset"])
        # Its last message may be looked up just before the sync brings the count.
        entry = self.until(lambda: (e := self.entry(GROUP)) and e["last"] and e["unread"] and e)
        self.assertEqual((entry["unread"], entry["last"]["text"], entry["last"]["name"]), (2, "who's in?", "Bob"))
        self.assertTrue(self.good("GET", "news", after=1, wait=5)["reset"])

    def test_the_last_one_edited_then_deleted(self):
        self.connect()
        last = self.s.text(DM, "see you at 5", ANN)
        self.until(lambda: self.entry(DM)["last"]["text"] == "see you at 5")
        self.s.text(DM, "* at 6", ANN, **{"m.new_content": {"msgtype": "m.text", "body": "see you at 6"}, "m.relates_to": {"rel_type": "m.replace", "event_id": last}})
        self.until(lambda: self.entry(DM)["last"]["text"] == "see you at 6")
        self.s.redact(DM, last)
        self.until(lambda: (self.entry(DM)["last"] or {}).get("text") == "hi Ann")

    def test_left_room_goes_and_synapse_away_comes_back(self):
        self.connect()
        self.s.leave(GROUP)
        self.until(lambda: not self.entry(GROUP))
        self.s.down = True
        self.until(lambda: self.good("GET", "status")["error"] == "unreachable")
        self.assertTrue(self.entry(DM))  # the list stays
        self.s.down = False
        self.s.text(DM, "back", ANN)
        self.until(lambda: self.entry(DM)["last"]["text"] == "back")
        self.assertEqual(self.good("GET", "status")["error"], "")

    def test_which_app_and_what_kind(self):
        def room(heroes=(), name="", **b):
            r = chats_rooms.Room("!x:test")
            r.summary({"m.heroes": list(heroes), "m.joined_member_count": len(heroes) + 1})
            if name:
                r.note({"type": "m.room.name", "sender": ANN, "state_key": "", "content": {"name": name}})
            if b:
                r.note({"type": b.pop("event", "m.bridge"), "sender": WABOT, "state_key": "x", "content": b})
            return r
        self.assertEqual(room(["@discord_1:test"], protocol={"id": "discordgo"}).app(), "discord")
        self.assertEqual(room(event="uk.half-shot.bridge", protocol={"id": "instagram"}).app(), "instagram")
        self.assertEqual(room(["@signal_ab-c:test"]).app(), "signal")
        self.assertEqual(room(["@ann:test"]).app(), "")
        self.assertTrue(room(["@ann:test"]).direct(set()))
        self.assertFalse(room(["@ann:test", "@bob:test"]).direct(set()))
        self.assertFalse(room(["@whatsapp_1:test"], "Two of us", protocol={"id": "whatsapp"}).direct(set()))

    def test_which_ones_the_import_made(self):
        def room(name="Hut (Signal)", topic="Imported from Beeper: Signal, until 2026-12-01", by=ME, topic_by=ME, member="", sender="", bridged=False, invited=""):
            r = chats_rooms.Room("!x:test", me=ME)
            for kind, who, content in (("m.room.create", by, {}), ("m.room.name", ME, {"name": name}), ("m.room.topic", topic_by, {"topic": topic})):
                r.note({"type": kind, "sender": who, "state_key": "", "content": content})
            for who, key in ((member, member), (ANN, invited)):
                if key:
                    r.note({"type": "m.room.member", "sender": who, "state_key": key, "content": {}})
            if bridged:
                r.note({"type": "m.bridge", "sender": WABOT, "state_key": "x", "content": bridge("dm")[1]})
            if sender:
                r.saw({"type": "m.room.message", "sender": sender, "event_id": "$a", "origin_server_ts": 5, "content": {"msgtype": "m.text", "body": "x"}}, ME)
            return r
        r = room()
        self.assertEqual((r.old(), r.name(), r.app()), (True, "Hut", "signal"))
        for more in ({"by": ANN}, {"topic_by": ANN}, {"topic": "About Beeper"}, {"topic": ["Imported from Beeper: Signal, until"]}):
            self.assertFalse(room(**more).old(), more)
            self.assertEqual(room(**more).name(), "Hut (Signal)")
        # Its people say it as well, in it or writing, but only those of our own server.
        for more in ({"member": OLD_ANN}, {"sender": OLD_ANN}):
            r = room(topic="", **more)
            self.assertEqual((r.old(), r.name(), r.app()), (True, "Hut", "signal"))
        for user in ("@archive_0123456789abcdef:elsewhere", "@archive_0123456789abcdef:test:80", "@archive_ann:test", "@archive_0123456789abcdef0:test"):
            self.assertFalse(room(topic="", member=user, sender=user).old(), user)
        self.assertFalse(room(topic="", invited=OLD_ANN).old())
        # A live chat never is one, whoever names it and whoever is in it.
        r = room(bridged=True, member=OLD_ANN, sender=OLD_ANN)
        self.assertEqual((r.old(), r.name(), r.app()), (False, "Hut (Signal)", "whatsapp"))

    def test_a_long_old_name_was_cut(self):
        for title in ("x" * 150, *("x" * n for n in range(188, 201))):
            r = chats_rooms.Room("!x:test", me=ME)
            r.saw({"type": "m.room.message", "sender": OLD_ANN, "event_id": "$a", "origin_server_ts": 5, "content": {"msgtype": "m.text", "body": "x"}}, ME)
            r.note({"type": "m.room.topic", "sender": ME, "state_key": "", "content": IMPORTED[1]})
            r.note({"type": "m.room.name", "sender": ME, "state_key": "", "content": {"name": f"{title} (WhatsApp)"[:200]}})
            self.assertEqual(r.name(), title)

    def test_the_space_of_the_old_ones_isnt_a_chat(self):
        s = self.s
        s.room("!beeper:test", "Beeper archive", state=[("m.space.child", {"via": ["test"]}), IMPORTED])
        s.rooms["!beeper:test"]["events"][0][1]["content"]["type"] = "m.space"
        self.connect()
        self.assertFalse(self.entry("!beeper:test") or self.entry("!beeper:test", "archive"))


class Tells(ChatsCase):
    def setUp(self):
        super().setUp()
        self.told, self.keys = [], set()
        self.was = chats_alerts.notify, chats_alerts._since
        chats_alerts.notify, chats_alerts._since = lambda *a: self.told.append(a), NOON / 1000
        chats_alerts._told.clear()

    def tearDown(self):
        chats_alerts.notify, chats_alerts._since = self.was
        super().tearDown()

    def look(self):
        """What a look tells: [(title, body)]."""
        self.told.clear()
        chats_alerts.check_chats(lambda key: key not in self.keys and not self.keys.add(key))
        self.assertTrue(all((kind, opens) == ("chats", "app:chats") for kind, _, _, opens in self.told))
        return [(title, body) for _, title, body, _ in self.told]

    def came(self, room, text, sender, unread=1):
        at = self.s.text(room, text, sender)
        self.s.unread(room, unread)
        self.until(lambda: (e := self.entry(room) or self.entry(room, "archive")) and e["last"] and e["last"]["id"] == at and e["unread"] == unread)
        return at

    def test_who_and_where_but_not_what(self):
        self.assertEqual(self.look(), [])
        self.connect()
        self.assertEqual(self.look(), [])  # nothing unread
        self.came(DM, "the code is 1234", ANN)
        self.came(GROUP, "who's in?", BOB, 3)
        self.assertEqual(sorted(self.look()), [("Ann (WhatsApp)", "A new message"), ("Climbing (WhatsApp)", "3 new messages, the last from Bob")])
        self.assertEqual(self.look(), [])
        self.came(DM, "hello?", ANN, 2)
        self.assertEqual(self.look(), [])  # the same unread chat, a moment later
        self.good("POST", "read", {"room": DM, "id": self.s.text(DM, "x", ANN)})
        self.until(lambda: not self.entry(DM)["unread"])
        self.look()
        self.came(DM, "again", ANN)
        self.assertEqual(self.look(), [("Ann (WhatsApp)", "A new message")])
        chats_alerts._told.clear()  # a restart
        self.assertEqual(self.look(), [])

    def test_what_it_says_only_when_you_want_it(self):
        self.connect()
        self.assertFalse(self.good("GET", "status")["tell_text"])
        self.assertTrue(self.good("POST", "settings", {"tell_text": True})["tell_text"])
        self.came(GROUP, "two\nlines \u202eand more", BOB)
        self.assertEqual(self.look(), [("Climbing (WhatsApp)", "Bob: two lines and more")])
        self.came(DM, "hi", ANN)
        self.assertEqual(self.look(), [("Ann (WhatsApp)", "hi")])
        self.assertFalse(self.good("POST", "settings", {"tell_text": "yes"})["tell_text"])
        # Read without telling: kept here, so a device that doesn't know doesn't tell either.
        got = self.good("POST", "settings", {"quiet": True, "url": "http://elsewhere", "token": "x"})
        self.assertEqual((got["quiet"], got["tell_text"], got["url"]), (True, False, self.s.url))
        self.good("POST", "read", {"room": DM, "id": self.hello})
        self.assertNotIn("m.read", self.s.markers[-1][-1])
        self.assertIn("m.read.private", self.s.markers[-1][-1])
        self.assertTrue(self.good("GET", "status")["connected"])

    def test_what_tells_nothing(self):
        self.connect()
        self.came(OLD, "old", OLD_BOB)  # brought in
        self.came(BOT, "You're logged out", WABOT)  # the bridge itself
        self.came(GROUP, "Message not bridged", WABOT)
        self.came(DM, "mine", ME)
        self.s.text(DM, "muted, so never unread", ANN)
        self.until(lambda: self.entry(DM)["last"]["text"].startswith("muted"))
        self.s.unread(DM, 0)
        self.until(lambda: not self.entry(DM)["unread"])
        self.assertEqual(self.look(), [])

    def test_many_at_once_are_told_together(self):
        for n in range(6):
            self.s.room(f"!n{n}:test", f"Chat {n}", [(ANN, "Ann")])
        self.connect()
        for n in range(6):
            self.came(f"!n{n}:test", "x", ANN)
        title, body = self.look()[0]
        self.assertEqual((title, len(self.told), body.endswith(" and 2 more")), ("New messages in 6 chats", 1, True))

    def test_by_email_only_if_you_choose_it(self):
        self.assertIn("chats", notes_mail.TELLS)
        self.assertNotIn("chats", notes_mail.FIRST)
        self.assertIs(self.was[0], notifications.notify)


class Counts(ChatsCase):
    def test_the_past_is_counted_once_and_no_text_is_kept(self):
        for n in range(40):
            self.s.text(GROUP, f"private words {n}", BOB if n % 2 else ANN)
        self.s.text(GROUP, "mine")
        self.s.say(GROUP, "m.room.message", {"msgtype": "m.notice", "body": "bridged"}, WABOT)
        gone = self.s.text(GROUP, "oops", ANN)
        self.s.redact(GROUP, gone)
        self.connect()
        self.settled()
        self.assertEqual(self.counted(GROUP), {ANN: 20, BOB: 20, ME: 1})
        self.assertEqual(self.counted(DM), {ANN: 1, ME: 1})
        self.assertEqual((self.counted(BOT), self.counted(SECRET)), ({}, {}))
        self.assertEqual(self.rows("SELECT day FROM days WHERE room = ?", OLD), [(time.strftime("%Y-%m-%d", time.localtime(NOON / 1000 - 400 * 86400)),)])
        mine, theirs = self.rows("SELECT mine, theirs FROM sides WHERE room = ?", GROUP)[0]
        self.assertGreater(mine, theirs)
        for path in DATA.iterdir():
            if path.is_file():
                self.assertNotIn(b"private words", path.read_bytes(), path.name)

    def test_a_restart_counts_what_came_meanwhile(self):
        self.connect()
        self.settled()
        chats_sync._chats.stop.set()
        self.s.text(GROUP, "x", ANN)
        time.sleep(1.2)  # the wait that was on is over
        for n in range(120):  # more than one answer holds
            self.s.text(GROUP, str(n), BOB)
        self.s.room("!new:test", "New", [(BOB, "Bob")])
        for n in range(60):
            self.s.text("!new:test", str(n), BOB)
        chats_sync.start_chats()
        self.until(lambda: self.good("GET", "status")["ready"])
        self.settled()
        self.assertEqual(self.counted(GROUP), {ANN: 1, BOB: 120})
        self.assertEqual(self.counted("!new:test"), {BOB: 60})
        self.assertEqual(self.counted(DM), {ANN: 1, ME: 1})

    def test_a_synapse_that_lost_its_place_starts_over(self):
        self.connect()
        self.settled()
        self.s.forget_tokens_before = self.s.pos + 1
        self.s.text(DM, "one more", ANN)
        self.until(lambda: self.counted(DM) == {ANN: 2, ME: 1})
        self.settled()
        self.assertEqual(self.counted(DM), {ANN: 2, ME: 1})

    def test_a_chat_whose_past_cant_be_read_holds_nothing_up(self):
        for room in (DM, GROUP):
            for n in range(30):
                self.s.text(room, str(n), ANN)
        self.s.slow_rooms.add(DM)
        self.connect()
        self.until(lambda: self.counted(GROUP) == {ANN: 30})
        self.s.text(GROUP, "live", BOB)
        self.until(lambda: self.entry(GROUP)["last"]["text"] == "live")
        self.s.slow_rooms.clear()
        self.until(lambda: self.counted(DM) == {ANN: 31, ME: 1})


class Messages(ChatsCase):
    def test_pages_backwards(self):
        for n in range(25):
            self.s.text(GROUP, f"m{n}", BOB)
        self.connect()
        seen, at = [], ""
        for _ in range(10):
            got = self.listed(GROUP, n=10, **({"before": at} if at else {}))
            seen += [m["text"] for m in got["messages"]]
            at = got["older"]
            if not at:
                break
        self.assertEqual(seen, [f"m{n}" for n in reversed(range(25))])
        self.assertEqual((got["messages"][0]["name"], got["messages"][0]["picture"]), ("Bob", "test/face3"))

    def test_edits_replies_reactions_deleted(self):
        s, rel = self.s, "m.relates_to"
        first = s.text(DM, "helo", ANN)
        s.text(DM, "* hello", ANN, **{"m.new_content": {"msgtype": "m.text", "body": "hello again"}, rel: {"rel_type": "m.replace", "event_id": first}})
        s.text(DM, "* forged", ME, **{"m.new_content": {"msgtype": "m.text", "body": "forged"}, rel: {"rel_type": "m.replace", "event_id": self.hello}})
        s.text(DM, "> <@whatsapp_491:test> helo\n> more\n\nhey", ME, **{rel: {"m.in_reply_to": {"event_id": first}}})
        for who, key in ((ANN, "\U0001f44d"), (ME, "\U0001f44d"), (BOB, "\u2764\ufe0f"), (ANN, "\U0001f44d")):
            s.say(DM, "m.reaction", {rel: {"rel_type": "m.annotation", "event_id": first, "key": key}}, who)
        taken = s.say(DM, "m.reaction", {rel: {"rel_type": "m.annotation", "event_id": first, "key": "\U0001f622"}}, BOB)
        s.redact(DM, taken)
        s.redact(DM, s.text(DM, "never mind", ANN))
        self.connect()
        got = self.listed()["messages"]
        self.assertEqual([m["text"] for m in got], ["hey", "hello again", "hi Ann", "hello"])
        self.assertEqual([m["edited"] for m in got], [False, True, False, False])
        self.assertEqual(got[0]["reply"], {"id": first, "name": "Ann", "mine": False, "kind": "text", "text": "hello again"})
        self.assertEqual(sorted((r["count"], r["mine"], r["who"]) for r in got[1]["reactions"]), [(1, False, ["whatsapp_492"]), (2, True, ["Ann", "Me"])])

    def test_what_a_page_lacks(self):
        s, rel = self.s, "m.relates_to"
        s.text(DM, "answer", ANN, **{rel: {"m.in_reply_to": {"event_id": self.hello}}})
        s.say(DM, "m.reaction", {rel: {"rel_type": "m.annotation", "event_id": self.hello, "key": "x"}}, ANN)
        self.connect()
        got = self.listed(n=2)
        self.assertEqual([m["text"] for m in got["messages"]], ["answer"])
        self.assertEqual(got["messages"][0]["reply"]["text"], "hello")
        self.assertEqual(got["late"], {self.hello: [{"key": "x", "count": 1, "mine": False, "who": ["Ann"]}]})
        self.assertTrue(got["older"])

    def test_a_page_of_reactions_goes_on_to_a_message(self):
        for n in range(6):
            self.s.say(DM, "m.reaction", {"m.relates_to": {"rel_type": "m.annotation", "event_id": self.hello, "key": str(n)}}, ANN)
        self.connect()
        self.assertEqual(self.listed(n=3)["messages"][0]["text"], "hi Ann")

    def test_files(self):
        self.s.say(DM, "m.room.message", {"msgtype": "m.image", "body": "look", "filename": "a.jpg", "url": "mxc://test/abc", "info": {"mimetype": "image/jpeg", "w": 40, "h": 30, "size": 9}}, ANN)
        self.s.say(DM, "m.room.message", {"msgtype": "m.file", "body": "b.pdf", "url": "mxc://test/../x", "info": "no"}, ANN)
        self.connect()
        pdf, photo = self.listed()["messages"][:2]
        self.assertEqual((photo["kind"], photo["text"]), ("image", "look"))
        self.assertEqual(photo["file"], {"media": "test/abc", "thumb": "", "name": "a.jpg", "type": "image/jpeg", "size": 9, "w": 40, "h": 30, "duration": None})
        self.assertEqual((pdf["text"], pdf["file"]["media"], pdf["file"]["name"]), ("", "", "b.pdf"))

    def test_encrypted_chat(self):
        self.connect()
        got = self.listed(SECRET)
        self.assertEqual((got["encrypted"], got["messages"]), (True, []))
        self.assertEqual(self.ask("POST", "send", {"room": SECRET, "text": "x", "txn": "abcdefgh1"})[0], 400)
        self.assertEqual(self.ask("PUT", "file", b"x", room=SECRET, name="a", txn="abcdefgh1")[0], 400)
        self.assertEqual((self.s.sent, self.s.media), ([], {}))

    def test_around_and_forwards(self):
        ids = [self.s.text(GROUP, f"m{n}", BOB) for n in range(30)]
        self.connect()
        got = self.good("GET", "around", room=GROUP, id=ids[10], n=6)
        self.assertEqual([m["text"] for m in got["messages"]], [f"m{n}" for n in range(13, 6, -1)])
        self.assertEqual([m["text"] for m in self.listed(GROUP, before=got["older"], n=3)["messages"]], ["m6", "m5", "m4"])
        on = self.listed(GROUP, after=got["newer"], n=3)
        self.assertEqual([m["text"] for m in on["messages"]], ["m16", "m15", "m14"])
        rest = self.listed(GROUP, after=on["newer"], n=50)
        self.assertEqual((rest["messages"][0]["text"], rest["newer"]), ("m29", ""))

    def test_search(self):
        found = self.s.text(GROUP, "bring the rope", BOB)
        self.s.text(GROUP, "* ropes", BOB, **{"m.new_content": {"msgtype": "m.text", "body": "bring both ropes"}, "m.relates_to": {"rel_type": "m.replace", "event_id": found}})
        self.s.text(OLD, "a rope", OLD_ANN)
        self.connect()
        got = self.good("GET", "search", q="rope")
        self.assertEqual([(r["text"], r["chat"], r["archived"], r["app"]) for r in got["results"]],
                         [("a rope", "Hut trip", True, "whatsapp"), ("bring both ropes", "Climbing", False, "whatsapp")])
        self.assertEqual((got["results"][1]["id"], got["results"][1]["edited"], got["next"]), (found, True, "more"))
        self.assertEqual(len(self.good("GET", "search", q="rope", room=OLD)["results"]), 1)
        self.assertEqual(self.ask("GET", "search", q=" ")[0], 400)

    def test_ids_are_checked(self):
        self.connect()
        before = len(self.s.asked)
        for room in ("", "ann:test", "!a/../b?x:test", "!a b:test", "!ann:test/../../x", "!ann:te%73t", "!ann:test\n"):
            self.assertEqual(self.ask("GET", "messages", room=room)[0], 400, room)
        for event in ("", "e1", "$e1?x", "$e1#", "$e1:te/st"):
            self.assertEqual(self.ask("GET", "around", room=DM, id=event)[0], 400, event)
            self.assertEqual(self.ask("POST", "read", {"room": DM, "id": event})[0], 400, event)
        self.assertEqual(self.ask("GET", "messages", room=DM, before="a b")[0], 400)
        self.assertEqual(self.ask("GET", "messages", room="!nobody:test")[0], 404)
        self.assertEqual([a for a in self.s.asked[before:] if a[1] != "client/v3/sync" and a[2].get("limit") != "20"], [])


class Sending(ChatsCase):
    def send(self, **more):
        return self.ask("POST", "send", {"room": DM, "text": "on my way", "txn": "txn-0001", **more})

    def test_text_and_reply(self):
        self.connect()
        code, got = self.send(reply=self.hello)
        self.assertEqual((code, got["ok"]), (200, True))
        self.assertEqual(self.s.sent, [(DM, "m.room.message", {"msgtype": "m.text", "body": "on my way", "m.mentions": {}, "m.relates_to": {"m.in_reply_to": {"event_id": self.hello}}})])
        self.until(lambda: self.entry(DM)["last"]["id"] == got["id"])

    def test_a_retry_never_sends_twice(self):
        self.connect()
        self.s.lose_answers = 1
        self.assertEqual(self.send()[0], 502)
        code, got = self.send()
        self.assertEqual((code, len(self.s.sent)), (200, 1))
        self.assertEqual(self.send()[1]["id"], got["id"])
        self.assertEqual(len(self.s.sent), 1)

    def test_what_isnt_sent(self):
        self.connect()
        for more in ({"text": " "}, {"text": None}, {"text": "x" * 40001}, {"txn": ""}, {"txn": "a/b/c/d/e"}, {"txn": None}, {"reply": "e1"}, {"room": None}):
            self.assertEqual(self.send(**more)[0], 400, str(more)[:50])
        self.assertEqual(self.s.sent, [])

    def test_reaction(self):
        self.connect()
        for txn in ("react-001", "react-002"):  # the second time it's there already
            self.assertTrue(self.good("POST", "react", {"room": DM, "id": self.hello, "key": "\U0001f44d", "txn": txn})["ok"])
        self.assertEqual(len(self.s.sent), 1)
        self.assertEqual(self.listed()["messages"][-1]["reactions"], [{"key": "\U0001f44d", "count": 1, "mine": True, "who": ["Me"]}])
        self.assertEqual(self.ask("POST", "react", {"room": DM, "id": self.hello, "key": "", "txn": "react-003"})[0], 400)

    def test_photo(self):
        self.connect()
        data = bytes(range(256)) * 3000
        self.good("PUT", "file", data, {"Content-Type": "image/png"}, room=DM, name="p\u00e9ak.png", txn="photo-001", caption="the peak", w=800, h="6OO")
        self.assertEqual(self.s.media["up0"], ("image/png", data, "p\u00e9ak.png"))
        self.assertEqual(self.s.sent[0][2], {"msgtype": "m.image", "body": "the peak", "filename": "p\u00e9ak.png", "url": "mxc://test/up0", "info": {"mimetype": "image/png", "size": len(data), "w": 800}, "m.mentions": {}})
        self.good("PUT", "file", b"<svg/>", {"Content-Type": "image/svg+xml"}, room=DM, name="a.svg", txn="photo-002")
        self.assertEqual((self.s.sent[1][2]["msgtype"], self.s.sent[1][2]["body"]), ("m.file", "a.svg"))

    def test_file_limits(self):
        self.connect()
        self.assertEqual(self.ask("PUT", "file", b"", room=DM, name="a", txn="photo-001")[0], 400)
        self.assertEqual(self.ask("PUT", "file", b"x", room=DM, name="\u202e", txn="photo-001")[0], 400)
        c = http.client.HTTPConnection("127.0.0.1", self.home.server_port, timeout=10)
        c.putrequest("PUT", f"/api/chats/file?room={DM}&name=a&txn=photo-001")
        c.putheader("Cookie", self.cookie)
        c.putheader("Content-Length", str(chats.FILE_MOST + 1))
        c.endheaders()
        self.assertEqual(c.getresponse().status, 413)
        c.close()
        self.assertEqual(self.s.media, {})

    def test_read(self):
        self.s.unread(DM, 3)
        self.connect()
        self.assertEqual(self.entry(DM)["unread"], 3)
        self.good("POST", "read", {"room": DM, "id": self.hello})
        self.assertEqual(self.entry(DM)["unread"], 0)
        self.good("POST", "read", {"room": DM, "id": self.hello, "quiet": True})
        self.assertEqual(self.s.markers, [(DM, {"m.fully_read": self.hello, "m.read": self.hello}), (DM, {"m.fully_read": self.hello, "m.read.private": self.hello})])


class Media(ChatsCase):
    def test_only_plain_pictures_open(self):
        self.connect()
        for name, (kind, inline) in {"jpg": ("image/jpeg", True), "ogg": ("audio/ogg; codecs=opus", True), "svg": ("image/svg+xml", False), "html": ("text/html", False), "pdf": ("application/pdf", False), "odd": ("IMAGE/SVG+XML", False)}.items():
            self.s.media[name] = (kind, b"data", f"x.{name}")
            code, got = self.ask("GET", f"media/test/{name}")
            self.assertEqual((code, got), (200, b"data"))
            self.assertEqual(self.headers["Content-Type"], kind.split(";")[0] if inline else "application/octet-stream")
            self.assertEqual(self.headers["Content-Disposition"], "inline" if inline else f"attachment; filename*=UTF-8''x.{name}")
            self.assertEqual(self.headers["X-Content-Type-Options"], "nosniff")
            self.assertIn("sandbox", self.headers["Content-Security-Policy"])
        self.ask("GET", "media/test/jpg", download=1)
        self.assertEqual(self.headers["Content-Disposition"], "attachment; filename*=UTF-8''x.jpg")

    def test_a_small_one(self):
        self.connect()
        self.s.media["jpg"] = ("image/jpeg", b"data", "x.jpg")
        self.assertEqual(self.ask("GET", "media/test/jpg", w=96)[0], 200)
        asked = [(p, q) for _, p, q in self.s.asked if "media" in p]
        self.assertEqual(asked, [("client/v1/media/thumbnail/test/jpg", {"width": "96", "height": "96", "method": "crop"})])
        self.assertEqual(self.ask("GET", "media/test/jpg", w=97)[0], 400)

    def test_bad_references(self):
        self.connect()
        for ref in ("test/../jpg", "../test/jpg", "test", "test/a/b", "test/%2e%2e", ".%2e/x"):
            self.assertEqual(self.ask("GET", f"media/{ref}")[0], 400, ref)
        self.assertEqual(self.ask("GET", "media/test/nothing")[0], 404)
        self.assertEqual([p for _, p, _ in self.s.asked if "media" in p], ["client/v1/media/download/test/nothing"])


if __name__ == "__main__":
    unittest.main()
