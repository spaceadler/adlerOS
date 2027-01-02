"""Messages a day with its switch in Metrics, and your mood beside them: off
counts and reads nothing, on again misses no day, and what's counted is only
of people who are certain. Run with the other tests of Chats, for its Synapse."""
import datetime as dt
import json
import time
import unittest
from unittest import mock

from test_chats import ANN, BOB, DM, GROUP, ME
from test_chats_people import HOSTILE, MIRA, MIRA_OLD, MIRA_SIGNAL, OLD_DM, SIG, UTC, WA, PeopleCase, bridge

from core.config import DATA
from features import chats_alerts, chats_people, metrics, metrics_page, suggest_kept, texting
from features.mood import FIRST
import register

EAST = dt.timezone(dt.timedelta(hours=9))


class Case(PeopleCase):
    def setUp(self):
        super().setUp()
        for name in ("metrics.json", "suggestions.db"):
            (DATA / name).unlink(missing_ok=True)
        gone = mock.patch.object(texting, "gone", lambda: self.gone)
        gone.start()
        self.addCleanup(gone.stop)
        self.gone = set()

    def tearDown(self):
        (DATA / "metrics.json").unlink(missing_ok=True)
        super().tearDown()

    def days(self, room):
        return sum(n for n, in self.rows("SELECT n FROM days WHERE room = ?", room))

    def came(self, room, text="x", who=ANN, **more):
        """One more message, and adlerOS has it."""
        its_id = self.s.text(room, text, who, **more)
        self.until(lambda: ((self.entry(room) or {}).get("last") or {}).get("id") == its_id)
        self.quiet()

    def quiet(self):
        """Everything up to now is taken in and written down."""
        self.until(lambda: self.rows("SELECT value FROM here WHERE key = 'next'") == [(f"s{self.s.pos}",)])


class Off(Case):
    def test_on_again_misses_no_day(self):
        self.connect()
        self.settled()
        self.came(GROUP, who=BOB)
        before = self.days(GROUP)
        metrics_page.turn("texts", on=False)
        for n in range(30):
            self.s.text(GROUP, str(n), BOB)
        self.s.room("!new:test", "New", [(BOB, "Bob")])
        for n in range(20):
            self.s.text("!new:test", str(n), BOB)
        self.came(GROUP, who=ANN)
        self.assertEqual((self.days(GROUP), self.days("!new:test")), (before, 0))
        self.assertEqual(self.ask("GET", "days", **{"from": "2026-01-01", "to": "2026-01-02"})[0], 409)
        self.assertEqual(register.between("2026-01-01", "2026-01-02", UTC, apps=("chats",)), ({}, {"chats": "off in Metrics"}))
        self.assertEqual(self.page()["years"], [])
        metrics_page.turn("texts", on=True)
        self.came(GROUP, who=ANN)
        self.until(lambda: self.days("!new:test") == 20)
        self.settled()
        self.assertEqual((self.days(GROUP), self.days("!new:test"), self.days(DM)), (before + 32, 20, 2))
        self.assertEqual(self.rows("SELECT * FROM here WHERE key = 'off'"), [])

    def test_off_from_the_beginning(self):
        metrics_page.turn("texts", on=False)
        for n in range(30):
            self.s.text(GROUP, str(n), BOB)
        self.connect()
        self.came(DM)
        self.assertEqual((self.rows("SELECT * FROM days"), self.rows("SELECT * FROM gaps")), ([], []))
        metrics_page.turn("texts", on=True)
        self.came(DM)
        self.until(lambda: self.days(GROUP) == 30)
        self.settled()
        self.assertEqual((self.days(GROUP), self.days(DM)), (30, 4))

    def test_deleted_and_counted_anew(self):
        self.connect()
        self.settled()
        everything = sorted(self.rows("SELECT * FROM days"))
        with self.assertRaises(ValueError):
            metrics_page.forget("texts")
        metrics_page.turn("texts", on=False)
        self.came(DM)
        self.assertEqual(sorted(self.rows("SELECT * FROM days")), everything)  # off deletes nothing
        metrics_page.forget("texts")
        self.assertEqual(self.rows("SELECT * FROM days"), [])
        metrics_page.turn("texts", on=True)
        self.came(DM)
        self.until(lambda: self.days(DM) == 4)
        self.settled()
        got = {(r, s): n for r, s, n in self.rows("SELECT room, sender, SUM(n) FROM days GROUP BY room, sender")}
        want = {(r, s): n for r, _, s, n in everything}
        self.assertEqual(got, {**want, (DM, ANN): want[DM, ANN] + 2})

    def test_waiting_has_its_own(self):
        self.connect()
        self.settled()
        metrics_page.turn("waiting", on=False)
        self.assertEqual(self.ask("GET", "waiting")[0], 409)
        with mock.patch.object(chats_people, "waiting") as asked:
            chats_alerts.tell_waiting(lambda _: True, dt.datetime.now())
            self.assertEqual(asked.call_count, 0)
        metrics_page.turn("waiting", on=True)
        metrics_page.turn("texts", on=False)
        self.came(DM)
        self.assertEqual(self.ask("GET", "waiting")[0], 200)
        sides = self.rows("SELECT mine, theirs FROM sides WHERE room = ?", DM)
        metrics_page.turn("waiting", on=False)
        self.came(DM)
        self.assertEqual(self.rows("SELECT mine, theirs FROM sides WHERE room = ?", DM), sides)  # kept for nobody now
        metrics_page.forget("waiting")
        self.assertEqual(self.rows("SELECT 1 FROM sides WHERE mine OR theirs"), [])
        self.assertTrue(self.rows("SELECT 1 FROM sides"))


class Beside(Case):
    def setUp(self):
        super().setUp()
        self.entries = []
        for name, what in (("trackers", lambda: [dict(FIRST["mood"])]), ("entries", lambda first, last, viewer: [e for e in self.entries if first <= e["day"] <= last])):
            patch = mock.patch.object(texting, name, what)
            patch.start()
            self.addCleanup(patch.stop)

    def view(self, first="2026-05-01", last="2026-05-31", viewer=UTC, person=""):
        return texting.beside(first, last, viewer, person)

    def at(self, text):
        """That moment by the clock here, in milliseconds."""
        return int(time.mktime(time.strptime(text, "%Y-%m-%d %H:%M")) * 1000)

    def on(self, got):
        return {d["day"]: (d["yours"], d["theirs"]) for d in got["days"] if d["yours"] or d["theirs"]}

    def test_by_the_day_and_only_who_is_certain(self):
        for who, when in ((MIRA, "2026-05-10 23:59"), (ME, "2026-05-11 00:00"), (ME, "2026-05-11 23:59"), (MIRA, "2026-05-12 00:01")):
            self.s.text(WA, "secret words", who, at=self.at(when))
        self.s.text(SIG, "not certain", MIRA_SIGNAL, at=self.at("2026-05-11 12:00"))  # nobody said whose it is
        self.s.text(GROUP, "a group", ANN, at=self.at("2026-05-11 12:00"))
        self.s.text(GROUP, "mine in a group", at=self.at("2026-05-11 12:00"))
        self.connect()
        self.settled()
        want = {"2026-05-10": (0, 1), "2026-05-11": (2, 0), "2026-05-12": (0, 1)}
        got = self.view()
        self.assertEqual(self.on(got), want)
        self.assertEqual(([p["id"] for p in got["people"]], got["others"], got["since"], len(got["days"])), (["aa"], [], "2026-05-10", 31))
        self.assertEqual(self.on(self.view(person="aa")), want)
        self.assertNotIn("words", json.dumps(got))
        self.say(SIG, "aa")  # now it's certain, and both apps count for her
        self.assertEqual(self.on(self.view())["2026-05-11"], (2, 1))
        for person in ("bb", HOSTILE, "aa' OR 1"):
            with self.assertRaises(LookupError):
                self.view(person=person)

    def test_a_group_with_one_other_is_still_a_group(self):
        self.s.room("!two:test", "Two", [(MIRA, "Mira")], state=[bridge("")])
        self.s.text("!two:test", "x", MIRA, at=self.at("2026-05-10 12:00"))
        self.connect()
        self.settled()
        self.assertEqual(self.on(self.view()), {})

    def test_the_old_chats_count_and_no_day_twice(self):
        for room, who in ((WA, MIRA), (OLD_DM, MIRA_OLD)):
            self.s.text(room, "x", who, at=self.at("2026-05-10 12:00"))
        self.s.text(OLD_DM, "x", MIRA_OLD, at=self.at("2026-04-02 12:00"))
        self.connect()
        self.settled()
        self.say(OLD_DM, "aa")
        got = self.view("2026-04-01", "2026-05-31")
        self.assertEqual((self.on(got)["2026-04-02"], got["since"]), ((0, 1), "2026-04-02"))

    def test_who_is_offered(self):
        self.s.text(WA, "x", MIRA, at=self.at("2026-05-10 12:00"))
        self.connect()
        self.settled()
        names = lambda: [[p["id"] for p in self.view()[k]] for k in ("people", "others")]
        self.assertEqual(names(), [["aa"], []])
        self.gone = {"aa"}  # died, or archived
        self.assertEqual(names(), [[], ["aa"]])
        self.assertEqual(self.on(self.view()), {})  # and not among everybody
        self.assertTrue(self.on(self.view(person="aa")))
        self.gone = set()
        suggest_kept.no(suggest_kept.PERSON, "aa")
        self.assertEqual(names(), [[], ["aa"]])

    def test_the_two_sides(self):
        for n in range(1, 31):
            for _ in range(3 if n % 2 else 1):
                self.s.text(WA, "x", MIRA, at=self.at(f"2026-05-{n:02d} 12:00"))
        self.entries = [{"day": f"2026-05-{n:02d}", "values": [["mood", 4 if n % 2 else 2], ["energy", 1]]} for n in range(1, 31)]
        self.connect()
        self.settled()
        got = self.view("2026-05-01", "2026-05-30")
        self.assertEqual(got["said"], {"usual": 2, "much": [15, 4.0], "rest": [15, 2.0]})
        self.assertEqual((got["days"][0]["mood"], got["days"][1]["mood"], got["mood"]["label"]), (4, 2, "Mood"))
        self.assertIsNone(self.view("2026-05-01", "2026-05-27")["said"])  # thirteen days on one side
        for first, last in (("2026-05-02", "2026-05-01"), ("2024-01-01", "2026-01-01"), ("x", "y")):
            with self.assertRaises(ValueError):
                self.view(first, last)

    def test_another_clock_is_said(self):
        self.s.text(WA, "x", MIRA, at=self.at("2026-05-10 12:00"))
        self.connect()
        self.settled()
        here = dt.datetime.now().astimezone().tzinfo
        self.assertEqual([self.view(viewer=z)["shifted"] for z in (here, EAST)], [False, True])

    def test_off(self):
        self.connect()
        self.settled()
        for which in ("mood-texting", "mood", "texts"):
            metrics_page.turn(which, on=False)
            with mock.patch.object(chats_people, "known") as asked, self.assertRaises(metrics.Off):
                self.view()
            self.assertEqual(asked.call_count, 0)
            metrics_page.turn(which, on=True)


if __name__ == "__main__":
    unittest.main()
