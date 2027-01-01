"""Chats, when somebody means harm: everything in a message, and every name, is
written by other people, so none of it may ever be more than text."""
import json
import threading
import time
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import test_chats as t
from test_chats import ANN, BOB, BOT, DM, GROUP, IMPORTED, ME, OLD, WABOT, bridge
from core.config import DATA
from features import chats, chats_clean, chats_rooms, chats_sync

ROBERT = "Robert'); DROP TABLE days;-- \" ${x} {0} %s\r\nSet-Cookie: a=b\r\n\r\n../../etc/passwd <script>alert(1)</script>"
LONG = "\U0001f9d1\u200d\U0001f680 long' \n" * 6000


class Canary:
    """A server that only notes who came. Nobody should."""
    def __enter__(self):
        came = self.came = []

        class Note(BaseHTTPRequestHandler):
            def do_GET(self):
                came.append((self.path, self.headers.get("Authorization")))
                self.send_response(200)
                self.end_headers()
            do_POST = do_HEAD = do_GET

            def log_message(self, *_):
                pass
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Note)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()


class OnlyText(t.ChatsCase):
    def test_sql_lines_paths_quotes_and_length_in_every_field(self):
        s, evil = self.s, "!evil:test"
        for n, bad in enumerate((ROBERT, LONG)):
            s.room(f"!evil{n}:test", bad, [(ANN, bad), (BOB, bad)], tags=[bad])
            for kind in ("m.text", "m.image", "m.file"):
                s.say(f"!evil{n}:test", "m.room.message", {"msgtype": kind, "body": bad, "filename": bad + "x", "url": bad, "info": {"mimetype": bad, "thumbnail_url": bad, "size": bad}}, ANN)
            s.say(f"!evil{n}:test", "m.reaction", {"m.relates_to": {"rel_type": "m.annotation", "event_id": s.text(f"!evil{n}:test", bad, BOB), "key": bad}}, ANN)
        self.connect()
        self.settled()
        for n, bad in enumerate((ROBERT, LONG)):
            room = evil.replace("evil", f"evil{n}")
            self.assertEqual(self.counted(room), {ANN: 3, BOB: 1})
            entry = self.entry(room)
            got = self.listed(room)["messages"]
            self.assertEqual(len(got), 4)
            for one in (entry["name"], *(m["name"] for m in got), *(r["key"] for m in got for r in m["reactions"])):
                self.assertTrue(0 < len(one) <= 200 and "\n" not in one and "\r" not in one, one[:80])
            for m in got[1:3]:
                self.assertEqual((m["file"]["media"], m["file"]["thumb"], m["file"]["type"], m["file"]["size"]), ("", "", "", None))
                self.assertFalse(set(m["file"]["name"]) & set('/\\\n\r"<>'), m["file"]["name"])
                self.assertLessEqual(len(m["file"]["name"]), 161)
        self.assertEqual(len(self.rows("SELECT name FROM sqlite_master WHERE type = 'table'")), 4)
        self.assertEqual(self.good("GET", "search", q=ROBERT[:30])["results"][0]["room"], "!evil0:test")
        self.assertEqual(sorted(p.name for p in DATA.iterdir() if "etc" in p.name or "passwd" in p.name), [])

    def test_sql_in_an_id_goes_nowhere(self):
        self.connect()
        before = len(self.s.asked)
        for bad in (ROBERT, "'; DROP TABLE days;--", "!a';--:test", "!a:test' OR 1=1", LONG):
            self.assertEqual(self.ask("GET", "messages", room=bad[:3000])[0], 400)
            self.assertEqual(self.ask("POST", "send", {"room": bad[:3000], "text": "x", "txn": "txn-0001"})[0], 400)
            self.assertEqual(self.ask("POST", "send", {"room": DM, "text": "x", "txn": bad[:3000]})[0], 400)
        self.assertEqual([a for a in self.s.asked[before:] if "send" in a[1]], [])

    def test_no_html_in_any_answer(self):
        html = {"format": "org.matrix.custom.html", "formatted_body": "<img src=x onerror=alert(1)>"}
        first = self.s.text(GROUP, "plain words", BOB, **html)
        self.s.text(GROUP, "* plain edit", BOB, **html, **{"m.new_content": {"msgtype": "m.text", "body": "plain edit", **html}, "m.relates_to": {"rel_type": "m.replace", "event_id": first}})
        self.s.text(GROUP, "answer", ANN, **html, **{"m.relates_to": {"m.in_reply_to": {"event_id": first}}})
        self.connect()
        self.until(lambda: self.entry(GROUP)["last"])
        for got in (self.good("GET", "list"), self.listed(GROUP), self.good("GET", "around", room=GROUP, id=first), self.good("GET", "search", q="plain")):
            self.assertNotIn("onerror", json.dumps(got))
            self.assertNotIn("formatted", json.dumps(got))

    def test_an_address_in_a_message_is_never_asked(self):
        with Canary() as canary:
            link = canary.url + "/look"
            self.s.text(GROUP, link, BOB, **{"url": link, "m.url_previews": [{"matched_url": link, "og:image": link}], "external_url": link})
            self.s.say(GROUP, "m.room.message", {"msgtype": "m.image", "body": link, "url": link, "info": {"thumbnail_url": link}}, BOB)
            self.s.say(GROUP, "m.room.avatar", {"url": link}, state_key="")
            self.connect()
            self.settled()
            photo = self.listed(GROUP)["messages"][0]
            self.good("GET", "search", q="look")
            self.assertEqual((photo["file"]["media"], photo["file"]["thumb"], self.entry(GROUP)["picture"]), ("", "", ""))
            self.assertEqual(self.ask("GET", "media/" + urllib.parse.quote(link, safe=""))[0], 400)
            self.assertEqual(canary.came, [])


class Unseen(t.ChatsCase):
    def test_names(self):
        for given, want in (("Ann\u202egpj.exe", "Anngpj.exe"), ("\u2066Ann\u2069\u200b\ufeff", "Ann"), ("A\u00adnn\u2028x\x00\x1b[31m", "Ann x[31m"), ("\u3164\u2800\u200e", ""), ("  a \t\n b ", "a b"),
                            ("\u0639\u0644\u064a", "\u0639\u0644\u064a"), ("\u0645\u06cc\u200c\u062e", "\u0645\u06cc\u200c\u062e"), ("A\u200dnn", "Ann"), ("\U0001f469\u200d\U0001f4bb\u2764\ufe0f", "\U0001f469\u200d\U0001f4bb\u2764\ufe0f"),
                            ("\ud800x", "x"), (None, ""), (["a"], ""), (7, "")):
            self.assertEqual(chats_clean.plain(given), want, ascii(given))

    def test_file_names(self):
        for given, want in (("../../etc/passwd", "_.._etc_passwd"), ("..", ""), (".bashrc", "bashrc"), ("photo\u202egnp.exe", "photognp.exe"), ('a"b\r\nc.pdf', "a_b c.pdf"), ("C:\\x\\y.txt", "C__x_y.txt"),
                            ("x" * 900 + ".pdf", "x" * 150 + ".pdf"), ("y." + "z" * 900, ("y." + "z" * 900)[:150]), (None, "")):
            self.assertEqual(chats_clean.safe_name(given), want, ascii(given)[:60])

    def test_text_keeps_its_lines_and_loses_what_turns_it(self):
        self.assertEqual(chats_clean.text("a\r\nb\tc\x00\x1b\u202ed \u0639"), "a\nb\tcd \u0639")
        self.assertEqual(len(chats_clean.text("x" * 10 ** 6)), chats_clean.TEXT_MOST)

    def test_a_name_of_nothing_shows_who_it_is(self):
        self.s.room("!x:test", "\u3164\u200b", [("@whatsapp_77:test", "\u202e\u2800")])
        self.s.text("!x:test", "hi", "@whatsapp_77:test")
        self.connect()
        self.assertEqual(self.until(lambda: self.entry("!x:test"))["name"], "whatsapp_77")
        self.assertEqual(self.listed("!x:test")["messages"][0]["name"], "whatsapp_77")


class Files(t.ChatsCase):
    def test_a_file_elsewhere_isnt_followed(self):
        self.connect()
        with Canary() as canary:
            self.s.moved_to = canary.url + "/steal"
            self.assertEqual(self.ask("GET", "media/test/moved")[0], 502)
            self.assertEqual(canary.came, [])
        before = len(self.s.asked)
        for ref in ("evil.example/abc", "127.0.0.1:80/abc", "test:80/abc"):
            self.assertEqual(self.ask("GET", f"media/{ref}")[0], 400, ref)
        self.assertEqual([a for a in self.s.asked[before:] if "media" in a[1]], [])

    def test_a_login_isnt_sent_on_either(self):
        with Canary() as canary:
            self.s.server.RequestHandlerClass.do_POST = lambda h: h.give(307, b"", "text/plain", [("Location", canary.url)])
            self.assertEqual(self.ask("POST", "connect", {"user": "me", "password": t.PASSWORD, "url": self.s.url})[0], 502)
            self.assertEqual(canary.came, [])

    def test_sizes(self):
        self.connect()
        self.s.media["big"] = ("image/png", b"x" * 5000, "big.png")
        was = chats.MEDIA_MOST, chats.THUMB_MOST
        chats.MEDIA_MOST, chats.THUMB_MOST = 4999, 10
        try:
            self.assertEqual(self.ask("GET", "media/test/big")[0], 400)
            self.assertEqual(self.ask("GET", "media/test/big", w=96)[0], 400)
        finally:
            chats.MEDIA_MOST, chats.THUMB_MOST = was
        # One that doesn't say how big it is, is cut off.
        answer = type("Answer", (), {"headers": {}, "status": 200, "read": lambda self, n: b"x" * n, "close": lambda self: None})()
        cut, got = chats.Passed(answer, 1000), 0
        while chunk := cut.read(300):
            got += len(chunk)
        self.assertEqual(got, 1000)

    def test_a_downloads_name(self):
        self.connect()
        for name, want in (("../../x\u202efdp.exe", "_.._xfdp.exe"), ("\u202e", "file"), ("r\u00e9sum\u00e9.html", "r%C3%A9sum%C3%A9.html")):
            self.s.media["f"] = ("text/html", b"<script>", name)
            self.assertEqual(self.ask("GET", "media/test/f")[0], 200)
            self.assertEqual(self.headers["Content-Disposition"], f"attachment; filename*=UTF-8''{want}")
            self.assertEqual((self.headers["Content-Type"], self.headers["X-Content-Type-Options"]), ("application/octet-stream", "nosniff"))


class Commands(t.ChatsCase):
    def test_a_bridges_own_chat_wants_bot(self):
        self.connect()
        self.assertEqual((self.entry(BOT)["bot"], self.entry(DM)["bot"], self.entry(GROUP)["bot"]), (True, False, False))
        for bot in ({}, {"bot": False}, {"bot": "true"}, {"bot": 1}):
            code, got = self.ask("POST", "send", {"room": BOT, "text": "logout", "txn": "txn-0001", **bot})
            self.assertEqual((code, got["bot"]), (409, True))
        self.assertEqual(self.ask("POST", "react", {"room": BOT, "id": self.hello, "key": "x", "txn": "txn-0002"})[0], 409)
        self.assertEqual(self.ask("PUT", "file", b"x", room=BOT, name="a", txn="txn-0003")[0], 409)
        self.assertEqual((self.s.sent, self.s.media), ([], {}))
        self.good("POST", "send", {"room": BOT, "text": "help", "txn": "txn-0004", "bot": True})
        self.assertEqual(len(self.s.sent), 1)

    def test_a_command_in_any_chat_wants_it_too(self):
        self.connect()
        for text in ("!wa delete-all-portals", "  !signal logout", "> <@x:test> quoted\n\n!wa logout", "!Discord x"):
            self.assertEqual(self.ask("POST", "send", {"room": DM, "text": text, "txn": "txn-0001"})[0], 409, text)
        self.assertEqual(self.ask("PUT", "file", b"x", room=DM, name="a", caption="!wa logout", txn="txn-0002")[0], 409)
        self.assertEqual(self.ask("PUT", "file", b"x", room=DM, name="!wa logout", txn="txn-0002")[0], 409)
        self.assertEqual(self.s.sent, [])
        for n, text in enumerate(("wow!", "! no", "no !wa", "!!")):
            self.good("POST", "send", {"room": DM, "text": text, "txn": f"txn-100{n}"})
        self.good("POST", "send", {"room": DM, "text": "!wa help", "txn": "txn-2000", "bot": True})

    def test_a_bot_by_another_name(self):
        bot = "@relay:test"
        self.s.room("!p:test", "Port", [(ANN, "Ann"), (bot, "Relay")])
        self.s.say("!p:test", "m.bridge", {**bridge("")[1], "bridgebot": bot}, bot, state_key="x")
        self.s.room("!relay:test", "", [(bot, "Ann")])
        self.connect()
        self.assertTrue(self.entry("!relay:test")["bot"])

    def test_nobody_hides_a_live_chat_by_its_name(self):
        self.s.room("!h:test", "Bank (WhatsApp)", [(ANN, "Ann"), (WABOT, "b")], state=[bridge(""), IMPORTED], tags=["m.lowpriority"])
        self.connect()
        self.assertTrue(self.entry("!h:test"))
        self.assertEqual(self.entry(OLD, "archive")["name"], "Hut trip")


def broken():
    """Events as nobody should send them."""
    base = {"type": "m.room.message", "sender": ANN, "event_id": "$odd", "origin_server_ts": 5, "content": {"msgtype": "m.text", "body": "odd"}}
    values = (None, [], {}, [[]], {"a": []}, 7, -1, 10 ** 400, 1e308, True, "", "x", "\ud800", "!" * 5000)
    out = [*values, {}]
    for field in (*base, "state_key", "unsigned", "redacts"):
        out += [{**base, "event_id": "$odd", field: v} for v in values]
        out.append({k: v for k, v in base.items() if k != field})
    for field in ("msgtype", "body", "filename", "url", "info", "m.relates_to", "m.new_content", "geo_uri"):
        for kind in ("m.text", "m.image", "m.location"):
            out += [{**base, "content": {"msgtype": kind, "body": "odd", field: v}} for v in values]
    for field in ("rel_type", "event_id", "key", "m.in_reply_to", "is_falling_back"):
        for how in ("m.replace", "m.annotation", "m.thread"):
            for kind in ("m.room.message", "m.reaction"):
                out += [{**base, "type": kind, "content": {**base["content"], "m.new_content": v, "m.relates_to": {"rel_type": how, "event_id": "$odd", "key": "k", field: v}}} for v in values]
    for kind in chats_rooms.STATE:
        for field in ("name", "url", "type", "replacement_room", "protocol", "bridgebot", "com.beeper.room_type.v2", "alias", "displayname", "avatar_url"):
            out += [{**base, "type": kind, "state_key": k, "content": {field: v}} for v in values for k in ("odd", ANN)]
    out += [{**base, "unsigned": {"m.relations": {"m.replace": v}}} for v in values]
    return out


class Broken(t.ChatsCase):
    def test_broken_events_stop_nothing(self):
        odd = broken()
        self.connect()
        # The test before this one may have left a last wait running.
        thread = self.until(lambda: len(on := [x for x in threading.enumerate() if x.name == "chats"]) == 1 and on[0])
        self.settled()
        # 10 ** 400 and 1e308 go over the wire as they are; so do lone surrogates.
        self.s.odd = [e for e in odd if "state_key" not in (e if isinstance(e, dict) else {})]
        first = self.s.text(GROUP, "still here", BOB)
        self.until(lambda: (self.entry(GROUP)["last"] or {}).get("id") in (first, "$odd"))
        for got in (self.listed(GROUP), self.good("GET", "around", room=GROUP, id=first), self.good("GET", "search", q="still")):
            self.assertIn("still here", [m["text"] for m in got.get("messages", got.get("results"))])
        self.s.odd = [e for e in odd if isinstance(e, dict) and "state_key" in e]
        self.s.text(DM, "and here", ANN)
        self.until(lambda: self.entry(DM)["last"]["text"] == "and here")
        self.s.odd = []
        self.s.text(DM, "after all that", ANN)
        self.until(lambda: self.entry(DM)["last"]["text"] == "after all that")
        self.assertTrue(thread.is_alive())
        self.assertEqual(self.good("GET", "status")["error"], "")
        self.assertEqual(len([x for x in threading.enumerate() if x.name == "chats"]), 1)

    def test_each_broken_event_by_itself(self):
        """The same ones, straight through what reads them, so none hides behind another."""
        conn = {"user": ME, "url": "http://127.0.0.1:1", "token": "x"}
        for e in broken():
            e = json.loads(json.dumps(e))
            state = chats_sync.Chats(conn)
            got = {"rooms": {"join": {GROUP: {"timeline": {"events": [e]}, "state": {"events": [e]}}}}}
            room = state.rooms[GROUP] = chats_rooms.Room(GROUP, state.bots, ME)
            chats_sync.apply_room(state, room, got["rooms"]["join"][GROUP])
            json.dumps(room.shown(set()))
            room.hidden(state.rooms), room.old()
            some = chats_clean.events([e, e])
            for one in some:
                one["content"].get("m.relates_to")  # its answers aren't fetched: nothing is there
            json.dumps(chats.dressed(GROUP, [x for x in some if not chats_clean.reply_to(x["content"]) or chats_clean.reply_to(x["content"]) == "$odd"], some, {}, conn))

    def test_odd_answers_of_synapse(self):
        conn = {"user": ME, "url": "http://127.0.0.1:1", "token": "x"}
        for v in (None, [], 7, "x", {"x": 1}, [[]], {"!a:test": None}, {"!a:test": []}, {"!a:test": {"timeline": [], "state": 7, "summary": [], "unread_notifications": "x", "account_data": {"events": [None, {"type": "m.tag", "content": 7}]}}}):
            for got in ({"rooms": v}, {"rooms": {"join": v, "leave": v, "invite": v}}, {"account_data": v}, {"account_data": {"events": v}}):
                chats_sync.apply(chats_sync.Chats(conn), got)

    def test_answers_and_edits_in_a_circle(self):
        s, rel = self.s, "m.relates_to"
        at = s.pos
        a, b, c, d = (f"$e{at + n}" for n in (1, 2, 3, 4))
        s.text(GROUP, "a", ANN, **{rel: {"m.in_reply_to": {"event_id": b}}})
        s.text(GROUP, "b", ANN, **{rel: {"m.in_reply_to": {"event_id": a}}})
        s.text(GROUP, "c", ANN, **{"m.new_content": {"msgtype": "m.text", "body": "c2", rel: {"rel_type": "m.replace", "event_id": c}}, rel: {"rel_type": "m.replace", "event_id": d}})
        s.text(GROUP, "d", ANN, **{"m.new_content": {"msgtype": "m.text", "body": "d2"}, rel: {"rel_type": "m.replace", "event_id": c}})
        own = s.text(GROUP, "e", ANN, **{rel: {"m.in_reply_to": {"event_id": f"$e{at + 5}"}}})
        for n in range(300):
            s.text(GROUP, f"* {n}", ANN, **{"m.new_content": {"msgtype": "m.text", "body": f"edit {n}"}, rel: {"rel_type": "m.replace", "event_id": own}})
        self.connect()
        got = self.listed(GROUP, n=100)["messages"]
        while len(got) < 3:
            got += self.listed(GROUP, n=100, before=f"s{at + 5}")["messages"]
        self.assertEqual([(m["text"], m["reply"]["id"]) for m in got], [("edit 299", own), ("b", a), ("a", b)])

    def test_a_message_from_the_future_doesnt_stay_on_top(self):
        self.s.text(DM, "from the future", ANN, at=int(time.time() * 1000) + 10 ** 11)
        self.s.text(DM, "now", ANN)
        self.connect()
        self.assertEqual(self.entry(DM)["last"]["text"], "now")
        self.settled()
        self.assertEqual(self.counted(DM), {ANN: 2, ME: 1})
        self.assertLess(self.rows("SELECT theirs FROM sides WHERE room = ?", DM)[0][0], time.time() * 1000)

    def test_reading_stays_quick(self):
        for bad in ("(" * 9000, "(archive " * 2000, "!\n" * 20000, "> <" * 20000, "> \n" * 20000, " \n" * 20000 + "x", "archive - " * 2000):
            began = time.process_time()
            room = chats_rooms.Room("!x:test")
            room.note({"type": "m.room.name", "sender": ANN, "state_key": "", "content": {"name": bad}})
            room.old()
            chats_rooms.said({"msgtype": "m.text", "body": bad, "m.relates_to": {"m.in_reply_to": {"event_id": "$a"}}})
            chats_rooms.COMMAND.search(bad)
            self.assertLess(time.process_time() - began, 0.5, bad[:10])


if __name__ == "__main__":
    unittest.main()
