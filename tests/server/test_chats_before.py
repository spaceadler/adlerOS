"""An old chat and the live one it goes on in, shown as one."""
import json
import threading
import unittest
from unittest import mock

from test_chats import ANN, GROUP, IMPORTED, ME, OLD, OLD_ANN, OLD_BOB, WABOT, BOT, ChatsCase
from chats_synapse import NOON

from features import chats_before, chats_people, people

LIVE, BEFORE, ALONE = "!live:test", "!before:test", "!alone:test"
DAY = 86400000


def there(app_id, kind="dm"):
    return "m.bridge", {"bridgebot": WABOT, "protocol": {"id": "whatsapp", "displayname": "WhatsApp"}, "channel": {"id": app_id}, "com.beeper.room_type.v2": kind}


class Before(ChatsCase):
    def setUp(self):
        super().setUp()
        chats_before._met.clear()
        chats_before._reactions.clear()
        s = self.s
        s.room(LIVE, members=[(ANN, "Ann S."), (WABOT, "WhatsApp bridge")], state=[there("10001@lid")])
        s.room(BEFORE, "Ann Stone (WhatsApp)", [(OLD_ANN, "Ann Stone")], state=[IMPORTED])
        s.room(ALONE, "Bob Hill (WhatsApp)", [(OLD_BOB, "Bob Hill")], state=[IMPORTED])
        chats_before.FILE.write_text(json.dumps({BEFORE: {"app": "whatsapp", "id": "10001@lid"}, ALONE: {"app": "whatsapp", "id": "10002@lid"}, OLD: {"app": "whatsapp", "id": "777000777@g.us"}}))

    def tearDown(self):
        chats_before.FILE.unlink(missing_ok=True)
        super().tearDown()

    def past(self, n=12):
        """n old messages, a minute apart, the last ones also in the live chat, but for one."""
        for i in range(n):
            self.s.text(BEFORE, f"o{i}", OLD_ANN if i % 2 else ME, at=NOON - DAY + i * 60000)
        for i in range(n - 4, n):
            if i != n - 2:
                self.s.text(LIVE, f"o{i}", ANN if i % 2 else ME, at=NOON - DAY + i * 60000)
        for i in range(6):
            self.s.text(LIVE, f"l{i}", ANN, at=NOON - 3600000 + i * 60000)
        return [f"o{i}" for i in range(n)] + [f"l{i}" for i in range(6)]

    def all_of(self, room, n):
        seen, at = [], ""
        for _ in range(40):
            got = self.good("GET", "messages", room=room, n=n, **({"before": at} if at else {}))
            seen += got["messages"]
            at = got["older"]
            if not at:
                return seen[::-1]
        self.fail("it never ends")

    def test_one_chat_in_the_list(self):
        self.past()
        self.connect()
        self.assertIsNone(self.entry(BEFORE))
        live, alone = self.entry(LIVE), self.entry(ALONE)
        self.assertEqual((live["before"], live["old"], live["goes_on"]), (BEFORE, False, False))
        self.assertEqual((alone["before"], alone["old"], alone["goes_on"], alone["app"]), ("", True, True, "whatsapp"))

    def test_every_message_once_and_in_order_whatever_the_page(self):
        want = self.past()
        self.connect()
        for n in (1, 2, 3, 5, 7, 40):
            with self.subTest(n=n):
                chats_before._met.clear()
                got = self.all_of(LIVE, n)
                self.assertEqual([m["text"] for m in got], want)
        self.assertEqual([m["text"] for m in got if m["old"]], want[:8] + ["o10"])
        self.assertEqual({m["name"] for m in got if m["old"] and not m["mine"]}, {"Ann Stone"})
        self.assertTrue(all(m["mine"] == (m["sender"] == ME) for m in got))
        self.assertEqual([m["text"] for m in self.all_of(BEFORE, 40)], want)  # by the old one's id too

    def test_a_deleted_message_doesnt_come_back_from_the_old_one(self):
        self.s.text(BEFORE, "first", OLD_ANN, at=NOON - DAY)
        self.s.text(BEFORE, "oops", OLD_ANN, at=NOON - DAY + 60000)
        self.s.text(LIVE, "first", ANN, at=NOON - DAY)
        self.s.redact(LIVE, self.s.text(LIVE, "oops", ANN, at=NOON - DAY + 60000))
        self.connect()
        self.assertEqual([m["text"] for m in self.all_of(LIVE, 40)], ["first"])

    def test_reactions_that_all_come_after_the_last_message(self):
        want, rel = self.past(), "m.relates_to"
        for i, (_, e) in enumerate([x for x in self.s.rooms[BEFORE]["events"] if x[1]["type"] == "m.room.message"] * 3):
            self.s.say(BEFORE, "m.reaction", {rel: {"rel_type": "m.annotation", "event_id": e["event_id"], "key": "abc"[i % 3]}}, OLD_ANN, at=NOON)
        self.s.say(ALONE, "m.reaction", {rel: {"rel_type": "m.annotation", "event_id": self.s.text(ALONE, "bye", OLD_BOB), "key": "x"}}, OLD_BOB)
        self.connect()
        got = self.all_of(LIVE, 3)
        self.assertEqual([m["text"] for m in got], want)
        self.assertTrue(all(m["reactions"] for m in got if m["old"]))
        self.assertEqual([(m["text"], m["reactions"][0]["key"]) for m in self.all_of(ALONE, 1)], [("bye", "x")])

    def test_a_live_chat_with_nothing_in_it_yet(self):
        self.s.text(BEFORE, "long ago", OLD_ANN, at=NOON - DAY)
        self.connect()
        self.assertEqual(self.until(lambda: self.entry(LIVE)["last"])["text"], "long ago")
        self.assertEqual([m["text"] for m in self.all_of(LIVE, 5)], ["long ago"])
        self.s.text(LIVE, "and now", ANN)
        self.assertEqual([m["text"] for m in self.all_of(LIVE, 5)], ["long ago", "and now"])

    def test_around_an_old_one_and_on_to_the_newest(self):
        want = self.past(30)
        self.connect()
        ids = {m["text"]: m["id"] for m in self.all_of(LIVE, 40)}
        for start in ("o3", "o24", "o25", "o28", "l2"):
            for n in (4, 9):
                with self.subTest(start=start, n=n):
                    got = self.good("GET", "around", room=LIVE, id=ids[start], n=n)
                    seen, older, newer = got["messages"][::-1], got["older"], got["newer"]
                    self.assertIn(start, [m["text"] for m in seen])
                    for _ in range(40):
                        if not newer:
                            break
                        got = self.good("GET", "messages", room=LIVE, n=n, after=newer)
                        seen, newer = seen + got["messages"][::-1], got["newer"]
                    for _ in range(40):
                        if not older:
                            break
                        got = self.good("GET", "messages", room=LIVE, n=n, before=older)
                        seen, older = got["messages"][::-1] + seen, got["older"]
                    self.assertEqual((older, newer), ("", ""))
                    self.assertEqual([t for i, t in enumerate(m["text"] for m in seen) if i == 0 or t != seen[i - 1]["text"]], want)

    def test_search_finds_it_once_and_in_the_live_one(self):
        self.past()
        self.connect()
        for text, n in (("o0", 1), ("o8", 1), ("o10", 2)):  # o1 is in o10 and o11 too
            got = [r for r in self.good("GET", "search", q=text, room=LIVE)["results"] if r["text"] == text]
            self.assertEqual([(r["room"], r["archived"]) for r in got], [(LIVE, False)], text)

    def test_going_on_asks_the_bridge_and_waits(self):
        s = self.s
        self.connect()
        self.assertEqual(self.ask("POST", "send", {"room": ALONE, "text": "hi", "txn": "abcdefgh1"})[0], 400)
        made = lambda: s.room("!new:test", members=[("@whatsapp_lid-10002:test", "Bob"), (WABOT, "WhatsApp bridge")], state=[there("10002@lid")])
        threading.Timer(1, made).start()
        self.assertEqual(self.good("POST", "go-on", {"room": ALONE}), {"room": "!new:test"})
        self.assertEqual([(x["room"], x["content"]["body"]) for x in self.sent()], [(BOT, "!wa start-chat 10002@lid")])
        self.assertEqual(self.good("POST", "go-on", {"room": ALONE}), {"room": "!new:test"})  # nothing more is asked
        self.assertEqual(len(self.sent()), 1)
        self.assertEqual(self.entry("!new:test")["before"], ALONE)

    def sent(self):
        out = []
        for room, r in self.s.rooms.items():
            out += [{"room": room, "content": e["content"]} for _, e in r["events"] if e["type"] == "m.room.message" and str(e["content"].get("body")).startswith("!wa")]
        return out

    def test_a_group_brings_in_the_groups(self):
        self.connect()
        was, chats_before.PATIENCE = chats_before.PATIENCE, 0.5
        try:
            code, got = self.ask("POST", "go-on", {"room": OLD})
        finally:
            chats_before.PATIENCE = was
        self.assertEqual((code, "in that group" in got["error"]), (400, True))
        self.assertEqual([x["content"]["body"] for x in self.sent()], ["!wa sync groups"])

    def test_what_isnt_gone_on_with(self):
        for bad in ("10002@lid\n!wa logout", "10002@lid x", "x@lid", "", 5, "10002@g.us"):
            chats_before.FILE.write_text(json.dumps({ALONE: {"app": "whatsapp", "id": bad}}))
            chats_before._kept["at"] = None
            self.assertFalse(chats_before.may_go_on(ALONE, True), bad)
        self.connect()
        self.assertEqual(self.ask("POST", "go-on", {"room": ALONE})[0], 400)
        self.assertEqual(self.ask("POST", "go-on", {"room": GROUP})[0], 400)
        self.assertEqual(self.ask("POST", "go-on", {"room": "!none:test"})[0], 404)
        self.assertEqual(self.sent(), [])
        for broken in ("[]", "{", '{"!x:test": 3}'):
            chats_before.FILE.write_text(broken)
            chats_before._kept["at"] = None
            self.assertEqual(chats_before.ids(), {})

    def test_the_same_person_and_each_day_once(self):
        self.past()
        self.connect()
        self.settled()
        me, chats = chats_people.known()
        self.assertEqual((chats[BEFORE]["on"], chats_people.key(chats[BEFORE])), (LIVE, chats_people.key(chats[LIVE])))
        with mock.patch.object(people, "said", lambda kind, user: "77" if user == OLD_ANN else None):
            self.assertEqual(chats_people.known()[1][LIVE]["person"], "77")
        from register import chats as registered
        day = registered.between("2025-12-31", "2026-01-01", None)
        self.assertEqual({t.key for t in day if t.key in (LIVE, BEFORE)}, {LIVE})


if __name__ == "__main__":
    unittest.main()
