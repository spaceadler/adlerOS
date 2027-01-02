"""Whose the accounts in Chats are, how much you wrote with whom, and who's
waiting: with hostile names, shared numbers and people with two accounts."""
import json
import os
import sqlite3
import time
import unittest
from datetime import datetime, timezone
from unittest import mock

from test_chats import ANN, BOB, DM, GROUP, IMPORTED, NOON, OLD, OLD_ANN, WABOT, ChatsCase, bridge

from core.config import DATA
from features import chats_alerts, chats_people, chats_rooms, chats_sync, company, people
import register

UTC = timezone.utc
MIRA, MIRA_SIGNAL, MIRA_OLD = "@whatsapp_41795550101:test", "@signal_0a1b2c3d-1111-4111-8111-0123456789ab:test", "@archive_00000000000000aa:test"
WA, SIG, OLD_DM = "!mira-wa:test", "!mira-sig:test", "!mira-old:test"
HOSTILE = "x'); DROP TABLE days;--\u202e<img src=x onerror=alert(1)>"
HOUR, DAY = 3600, 86400


def card(key, name, *phones, emails=()):
    return {"id": key, "name": name, "phones": [{"type": "", "value": p} for p in phones], "emails": [{"type": "", "value": e} for e in emails]}


CARDS = [card("aa", "Mira Falk", "+41 79 555 01 01"), card("bb", "Jonas Brandt", "044 555 02 02"), card("cc", "Ada Reed", "+41 41 555 77 77"), card("dd", "Ben Reed", "041 555 77 77")]


def ago(seconds):
    return int((time.time() - seconds) * 1000)


class PeopleCase(ChatsCase):
    """The chats of test_chats.py, and Mira with WhatsApp, Signal and an old chat."""

    def setUp(self):
        super().setUp()
        self.cards = list(CARDS)
        for module in (people, company):
            patch = mock.patch.object(module, "carddav_state", lambda: (None, self.cards))
            patch.start()
            self.addCleanup(patch.stop)
        people.FILE.unlink(missing_ok=True)
        people.forget()
        s = self.s
        s.room(WA, members=[(MIRA, "mira \u2728"), (WABOT, "WhatsApp bridge")], state=[bridge("dm")])
        s.room(SIG, members=[(MIRA_SIGNAL, "Mira")], state=[bridge("dm", "signal")])
        s.room(OLD_DM, "Mira Falk (WhatsApp)", [(MIRA_OLD, "Mira Falk")], state=[IMPORTED])

    def tearDown(self):
        people.FILE.unlink(missing_ok=True)
        people.forget()
        super().tearDown()

    def who(self, room):
        return self.good("GET", "who", room=room)

    def say(self, room, person):
        return self.good("POST", "who", {"room": room, "person": person})

    def page(self, person="aa"):
        return self.good("GET", "person", id=person)


class Numbers(PeopleCase):
    def test_a_whole_number_of_one_contact(self):
        for digits, person in (("41795550101", "aa"), ("41445550202", "bb"), ("44795550101", None), ("41415557777", None), ("795550101", None), ("99999441445550202", None), ("", None)):
            self.assertEqual(people.who_calls(digits), person, digits)
        self.cards = [card("aa", "A", "0041 79 555 01 01"), card("bb", "B", "+41 (0)44 555 02 02"), card("cc", "C", "117", "+", "555 01 01", HOSTILE), card("dd", "D", "+45 12 34 56 78"), card("dd", "D", "12345678")]
        people.forget()
        for digits, person in (("41795550101", "aa"), ("41445550202", "bb"), ("4512345678", "dd"), ("49117", None)):
            self.assertEqual(people.who_calls(digits), person, digits)

    def test_the_same_end_in_two_countries(self):
        self.cards = [card("aa", "A", "+41 79 555 01 01"), card("bb", "B", "+49 79 555 01 01")]
        people.forget()
        self.assertEqual((people.who_calls("41795550101"), people.who_calls("49795550101"), people.who_calls("33795550101")), ("aa", "bb", None))

    def test_only_whatsapp_of_your_own_server(self):
        me = "@me:test"
        for user in ("@whatsapp_41795550101:evil.example", "@whatsapp_lid-41795550101:test", "@telegram_41795550101:test", "@signal_41795550101:test", "@whatsapp_041795550101:test", "@whatsapp_41795550101x:test", "@whatsapp_٤١٧٩٥٥٥٠١٠١:test", "@me41795550101:test", "@archive_0123456789abcdef:test"):
            self.assertEqual(chats_people.whose(user, me), (None, ""), user)
        self.assertEqual(chats_people.whose(MIRA, me), ("aa", "number"))

    def test_without_an_address_book(self):
        def gone():
            raise OSError("away")
        with mock.patch.object(people, "carddav_state", gone), mock.patch.object(company, "carddav_state", gone):
            people.forget()
            self.connect()
            self.assertEqual(self.who(WA), {"ask": False, "person": None, "name": "", "how": "", "no": False, "maybe": []})
            self.assertEqual(self.page(), {"ready": True, "chats": [], "mine": 0, "theirs": 0, "years": [], "maybe": []})


class Whose(PeopleCase):
    def test_by_number_and_a_name_only_suggests(self):
        self.connect()
        got = self.who(WA)
        self.assertEqual((got["person"], got["name"], got["how"], got["maybe"]), ("aa", "Mira Falk", "number", []))
        for room in (SIG, OLD_DM):
            got = self.who(room)
            self.assertEqual((got["ask"], got["person"], got["how"], [m["id"] for m in got["maybe"]]), (True, None, "", ["aa"]), room)
        self.assertEqual([c["room"] for c in self.page()["chats"]], [WA])
        self.assertEqual({c["room"] for c in self.page()["maybe"]}, {SIG, OLD_DM})

    def test_a_name_somebody_gave_themselves_is_never_true(self):
        self.s.room("!false:test", members=[("@telegram_666:test", "Mira Falk")], state=[bridge("dm", "telegram")])
        self.s.text("!false:test", "it's me, new number", "@telegram_666:test", at=ago(5 * HOUR))
        self.connect()
        self.assertIsNone(self.who("!false:test")["person"])
        self.assertNotIn("!false:test", [c["room"] for c in self.page()["chats"]])
        self.assertIsNone(next(w for w in self.good("GET", "waiting")["items"] if w["room"] == "!false:test")["person"])
        t = register.get("chat", "!false:test", UTC)
        self.assertEqual((t.who, t.names, t.outside), ((), ("Mira Falk",), True))

    def test_a_number_two_contacts_have(self):
        self.s.room("!home:test", members=[("@whatsapp_41415557777:test", "Home")], state=[bridge("dm")])
        self.connect()
        got = self.who("!home:test")
        self.assertEqual((got["person"], {(m["id"], m["why"]) for m in got["maybe"]}), (None, {("cc", "has it too"), ("dd", "has it too")}))

    def test_saying_who_it_is_and_undoing_it(self):
        self.connect()
        got = self.say(SIG, "aa")
        self.assertEqual((got["person"], got["how"], got["was"]), ("aa", "said", None))
        got = self.say(SIG, "bb")
        self.assertEqual((got["person"], got["was"]), ("bb", "aa"))
        self.assertEqual(self.say(SIG, got["was"])["person"], "aa")
        # None of them beats the number.
        got = self.say(WA, "")
        self.assertEqual((got["person"], got["no"], got["maybe"], got["was"]), (None, True, [], None))
        self.assertEqual([c["room"] for c in self.page()["chats"]], [SIG])
        self.assertEqual(self.say(WA, None)["how"], "number")
        self.assertEqual(self.say(SIG, None)["how"], "")
        self.assertEqual(json.loads(people.FILE.read_text()), [])

    def test_what_cant_be_said(self):
        self.connect()
        for body, code in (({"room": GROUP, "person": "aa"}, 400), ({"room": OLD, "person": "aa"}, 400), ({"room": WA, "person": "zz"}, 400), ({"room": WA, "person": 5}, 400), ({"room": WA}, 400), ({"room": "!none:test", "person": "aa"}, 404), ({"room": None, "person": "aa"}, 404)):
            self.assertEqual(self.ask("POST", "who", body)[0], code, body)
        self.assertFalse(people.FILE.exists())

    def test_a_contact_thats_gone(self):
        self.connect()
        self.say(SIG, "aa")
        self.cards = self.cards[1:]
        people.forget()
        self.assertEqual((self.who(SIG)["person"], self.who(WA)["person"], self.page()["chats"]), (None, None, []))

    def test_a_group_makes_nobody_a_contact(self):
        self.s.room("!trio:test", "Mira Falk", [(MIRA, "Mira Falk"), (BOB, "Bob")], state=[bridge("")])
        self.s.text("!trio:test", "hi", MIRA)
        self.s.room("!old-trio:test", "Ski week (WhatsApp)", [(MIRA_OLD, "Mira Falk")], state=[IMPORTED])  # the only one who ever wrote
        self.s.text("!old-trio:test", "snow!", MIRA_OLD)
        self.connect()
        self.say(OLD_DM, "aa")
        self.assertEqual({c["room"] for c in self.page()["chats"]}, {WA, OLD_DM})
        for room in ("!trio:test", "!old-trio:test"):
            self.assertFalse(self.who(room)["ask"])
            self.assertEqual(register.get("chat", room, UTC).who, ())

    def test_your_own_account_in_the_chat(self):
        (DATA / "mail.json").write_text(json.dumps({"accounts": [{"id": "m", "email": "me@example.org", "sender": "Toni Sample"}]}))
        self.addCleanup((DATA / "mail.json").unlink)
        self.cards.append(card("me", "Toni Sample", "+41 79 555 99 99", emails=["me@example.org"]))
        people.forget()
        self.s.room("!both:test", members=[("@whatsapp_41795559999:test", "Toni"), ("@whatsapp_41445550202:test", "J")], state=[bridge("dm")])
        self.s.text("!both:test", "from my phone", "@whatsapp_41795559999:test", at=ago(5 * HOUR))
        self.connect()
        self.assertEqual(self.who("!both:test")["person"], "bb")
        self.assertNotIn("!both:test", [w["room"] for w in self.good("GET", "waiting")["items"]])


class Counted(PeopleCase):
    def wrote(self, room, sender, day, n=1):
        for i in range(n):
            self.s.text(room, "secret words", sender, at=int(datetime.fromisoformat(f"{day}T12:00:0{i}").replace(tzinfo=UTC).timestamp() * 1000))

    def test_one_person_with_two_accounts_and_an_old_chat(self):
        me = "@me:test"
        self.wrote(WA, MIRA, "2026-03-02", 3)
        self.wrote(WA, me, "2026-03-02", 1)
        self.wrote(SIG, MIRA_SIGNAL, "2026-03-02", 2)  # the last one a second before WhatsApp's
        self.wrote(OLD_DM, MIRA_OLD, "2026-03-02", 2)  # the same ones, brought in
        self.wrote(OLD_DM, MIRA_OLD, "2025-07-01", 4)
        self.wrote(GROUP, BOB, "2026-03-02", 5)
        self.connect()
        self.settled()
        self.say(SIG, "aa")
        self.say(OLD_DM, "aa")
        got = self.good("GET", "days", **{"from": "2026-03-02", "to": "2026-03-02"})
        self.assertEqual([(x["name"], x["person"], x["mine"], x["theirs"], x["apps"], x["days"]) for x in got["items"]], [("Mira Falk", "aa", 1, 5, ["Signal", "WhatsApp"], 1)])
        self.assertEqual(got["total"], 6)
        page = self.page()
        self.assertEqual([c["room"] for c in page["chats"]], [WA, SIG, OLD_DM])
        self.assertEqual(page["years"], [[2026, 6], [2025, 4]])
        self.assertEqual(datetime.fromtimestamp(page["mine"] / 1000, UTC).isoformat()[:10], "2026-03-02")
        self.wrote(GROUP, me, "2026-03-02")  # now it's yours too
        self.until(lambda: len(self.good("GET", "days", **{"from": "2026-03-02", "to": "2026-03-02"})["items"]) == 2)
        self.assertNotIn("secret", json.dumps([page, got]))

    def test_days_are_the_clocks_here(self):
        was = os.environ.get("TZ")
        self.addCleanup(lambda: (os.environ.pop("TZ", None) if was is None else os.environ.update(TZ=was), time.tzset()))
        os.environ["TZ"] = "CET-1CEST,M3.5.0,M10.5.0/3"
        time.tzset()
        for at in ("2026-03-01T22:59:59", "2026-03-01T23:00:00", "2026-07-01T21:59:59", "2026-07-01T22:00:00"):  # a second before midnight, and midnight
            self.s.text(WA, "x", MIRA, at=int(datetime.fromisoformat(at).replace(tzinfo=UTC).timestamp() * 1000))
        self.connect()
        self.settled()
        for day in ("2026-03-01", "2026-03-02", "2026-07-01", "2026-07-02"):
            self.assertEqual(self.good("GET", "days", **{"from": day, "to": day})["total"], 1, day)
            things = [t for t in register.between(day, day, UTC, apps=("chats",))[0]["chats"] if t.key == WA]
            self.assertEqual([(t.start, t.who, t.about) for t in things], [(day, ("aa",), "WhatsApp, 1 message")])

    def test_wrong_days(self):
        self.connect()
        for first, last in (("", ""), ("2026-03-02", "2026-03-01"), ("2026-01-01", "2026-12-31"), (HOSTILE, "2026-01-01")):
            self.assertEqual(self.ask("GET", "days", **{"from": first, "to": last})[0], 400)


class Waiting(PeopleCase):
    def items(self):
        return [w["room"] for w in self.good("GET", "waiting")["items"]]

    def test_who_waits_and_who_doesnt(self):
        s, n = self.s, 0

        def chat(seconds, sender=None, kind="dm", **more):
            nonlocal n
            n += 1
            user, room = f"@telegram_{n}:test", f"!w{n}:test"
            s.room(room, members=[(user, f"P{n}")], state=[bridge(kind, "telegram")])
            s.text(room, "secret words", sender or user, at=ago(seconds), **more)
            return room
        a, b = chat(4 * HOUR), chat(13 * DAY)
        chat(HOUR), chat(15 * DAY), chat(5 * HOUR, sender="@me:test"), chat(5 * HOUR, msgtype="m.notice")
        muted = chat(5 * HOUR)
        s.room("!g:test", "Group", [(ANN, "Ann"), (BOB, "Bob")], state=[bridge("")])
        s.text("!g:test", "anyone?", BOB, at=ago(5 * HOUR))
        s.text("!bot:test", "Logged out", WABOT, at=ago(5 * HOUR))
        s.text(OLD_DM, "old", MIRA_OLD, at=ago(5 * HOUR))
        s.rules = {"global": {"override": [{"rule_id": muted, "enabled": True, "actions": [], "conditions": [{"kind": "event_match", "key": "room_id", "pattern": muted}]}]}}
        self.connect()
        self.assertEqual(self.items(), [a, b])
        self.assertNotIn("secret", json.dumps(self.good("GET", "waiting")))

    def test_six_at_most_the_newest_first(self):
        for n in range(8):
            self.s.room(f"!w{n}:test", members=[(f"@telegram_{n}:test", HOSTILE)], state=[bridge("dm", "telegram")])
            self.s.text(f"!w{n}:test", "x", f"@telegram_{n}:test", at=ago(4 * HOUR + n * 60))
        self.connect()
        self.assertEqual(self.items(), [f"!w{n}:test" for n in range(6)])

    def test_not_waiting_until_they_write_again(self):
        self.s.text(WA, "one", MIRA, at=ago(9 * HOUR))
        self.connect()
        shown = self.good("GET", "waiting")["items"][0]
        self.assertEqual((shown["name"], shown["person"], shown["app_name"]), ("Mira Falk", "aa", "WhatsApp"))
        self.good("POST", "waiting", {"room": WA, "until": shown["time"]})
        self.assertEqual(self.items(), [])
        self.good("POST", "waiting", {"room": WA, "until": 0})
        self.assertEqual(self.items(), [WA])
        self.good("POST", "waiting", {"room": WA, "until": shown["time"]})
        self.s.text(WA, "two", MIRA, at=ago(8 * HOUR))
        self.until(lambda: self.items() == [WA])
        for body, code in (({"room": WA, "until": True}, 400), ({"room": WA, "until": "1"}, 400), ({"room": WA, "until": -1}, 400), ({"room": WA}, 400), ({"room": "!none:test", "until": 1}, 404)):
            self.assertEqual(self.ask("POST", "waiting", body)[0], code, body)

    def test_an_answer_in_another_app_counts(self):
        self.s.text(WA, "hi?", MIRA, at=ago(9 * HOUR))
        self.s.text(SIG, "here too", MIRA_SIGNAL, at=ago(7 * HOUR))
        self.connect()
        self.settled()
        self.assertEqual(self.items(), [SIG, WA])
        self.say(SIG, "aa")
        self.assertEqual(self.items(), [SIG])  # once
        self.s.text(SIG, "answer", at=ago(5 * HOUR))
        self.until(lambda: self.items() == [])

    def test_told_in_the_evening_only_when_you_want_it(self):
        told, keys = [], set()
        once = lambda key: key not in keys and not keys.add(key)
        self.s.text(WA, "secret words", MIRA, at=ago(9 * HOUR))
        self.connect()
        with mock.patch.object(chats_alerts, "notify", lambda *a: told.append(a)):
            look = lambda day, hour: (told.clear(), chats_alerts.check_chats(once, datetime(2027, 1, day, hour)), list(told))[-1]
            self.assertFalse(self.good("GET", "status")["tell_waiting"])
            self.assertEqual(look(2, 19), [])
            self.assertTrue(self.good("POST", "settings", {"tell_waiting": True})["tell_waiting"])
            self.assertEqual(look(2, 17), [])
            self.assertEqual(look(2, 18), [("chats", "Somebody is waiting for your answer", "Mira Falk", "app:chats")])
            self.assertEqual((look(2, 19), look(3, 18)), ([], []))  # once an evening, and a message once
            self.s.text(WA, "again", MIRA, at=ago(8 * HOUR))
            self.until(lambda: chats_people.waiting()[0]["time"] > ago(8.5 * HOUR))
            self.assertEqual(len(look(4, 18)), 1)


class Registered(PeopleCase):
    def test_found_by_name_and_by_the_contacts(self):
        self.connect()
        found = lambda words: [t.key for t in register.find(words, UTC, apps=("chats",))[0]["chats"]]
        self.assertEqual((found("climb"), found("falk whatsapp")), ([GROUP], sorted([WA, OLD_DM], key=found("falk whatsapp").index)))
        self.assertNotIn("!bot:test", found("whatsapp"))
        self.assertEqual(found("hello"), [])  # what was said isn't looked through
        self.assertIsNone(register.get("chat", "!none:test", UTC))
        self.assertTrue(all(t.outside for t in register.find("a", UTC, apps=("chats",))[0]["chats"]))

    def test_a_new_message_says_who_and_where(self):
        since = time.time() - 60
        self.s.text(WA, "the code is 1234", MIRA, at=ago(30))
        self.s.text(GROUP, "secret", BOB, at=ago(20))
        self.s.text(GROUP, "secret", MIRA, at=ago(10))
        self.s.text(DM, "mine", at=ago(5))
        self.s.text(OLD_DM, "old", MIRA_OLD, at=ago(5))
        self.connect()
        got = register.lately(since, UTC, apps=("chats",))[0]["chats"]
        self.assertEqual([(h.event, h.thing.key, h.thing.who, h.thing.names, h.words, h.outside) for h in got],
                         [("new", WA, ("aa",), (), "Mira Falk wrote (WhatsApp)", True), ("new", GROUP, (), ("Bob",), "Bob wrote in Climbing (WhatsApp)", True), ("new", GROUP, ("aa",), (), "Mira Falk wrote in Climbing (WhatsApp)", True)])
        self.assertEqual([h.id for h in got], [h.id for h in register.lately(since - 30, UTC, apps=("chats",))[0]["chats"]])
        self.assertNotIn("1234", repr(got))

    def test_away_and_not_connected(self):
        self.assertEqual(register.find("a", UTC, apps=("chats",)), ({}, {"chats": "not set up"}))
        for path, more in (("who", {"room": WA}), ("person", {"id": "aa"}), ("days", {"from": "2026-01-01", "to": "2026-01-01"}), ("waiting", {})):
            self.assertEqual(self.ask("GET", path, **more)[0], 409, path)
        self.connect()
        self.s.down = True
        self.until(lambda: self.good("GET", "status")["error"])
        self.assertEqual(self.who(WA)["person"], "aa")  # from before
        chats_sync.start_chats()  # a restart while Synapse is away
        self.assertEqual(register.find("a", UTC, apps=("chats",)), ({}, {"chats": "didn't answer"}))
        began = time.time()
        self.assertEqual((self.page()["ready"], self.good("GET", "waiting")["items"], self.good("GET", "days", **{"from": "2026-01-01", "to": "2026-01-01"})["total"]), (False, [], 0))
        self.assertLess(time.time() - began, 3)
        self.s.down = False

    def test_nothing_keeps_what_was_said(self):
        self.s.text(WA, "UNMISTAKABLE", MIRA, at=ago(9 * HOUR))
        self.connect()
        self.settled()
        self.say(SIG, "aa")
        self.page(), self.good("GET", "waiting"), self.good("POST", "waiting", {"room": WA, "until": 5})
        for file in DATA.rglob("*"):
            if file.is_file():
                self.assertNotIn(b"UNMISTAKABLE", file.read_bytes(), file.name)
        self.assertEqual({r[0] for r in sqlite3.connect(DATA / "chats.db").execute("SELECT name FROM sqlite_master WHERE type = 'table'")}, {"days", "sides", "gaps", "here", "calm"})


class Muted(unittest.TestCase):
    def test_only_whats_silent_and_about_one_chat(self):
        rule = lambda name, actions, **more: {"rule_id": name, "actions": actions, **more}
        room = lambda key="room_id", pattern="!b:test": [{"kind": "event_match", "key": key, "pattern": pattern}]
        rules = {"global": {"room": [rule("!a:test", ["dont_notify"]), rule("!loud:test", ["notify"]), rule("!off:test", [], enabled=False), rule(5, []), HOSTILE, None, rule("!odd:test", "x")],
                            "override": [rule("x", [], conditions=room()), rule(".m.rule.suppress_notices", [], conditions=room("content.msgtype", "m.notice")), rule("y", [], conditions=room() + room()), rule(".m.rule.master", [], enabled=False, conditions=[]), rule("z", [], conditions=5)]}}
        self.assertEqual(chats_rooms.muted(rules), {"!a:test", "!b:test"})
        for broken in (None, [], {"global": []}, {"global": {"room": 5, "override": {}}}):
            self.assertEqual(chats_rooms.muted(broken), set())


if __name__ == "__main__":
    unittest.main()
