"""The alarm that goes by the first event (features/time_alarm.py): it's only
ever earlier than its own time, never earlier than you said, and at its own time
whenever anything is wrong. Days on which the clocks change, midnight, other
zones, and events somebody else put there."""
import datetime as dt
import json
from unittest import mock
from zoneinfo import ZoneInfo

from world import DATA, HERE, World, event, more_events, without, write

from features import house, time_alarm as alarm
from features import time_watch
from features.clock import CLOCK_FILE

DAY = dt.date(2026, 5, 13)
SPRING, AUTUMN = dt.date(2026, 3, 29), dt.date(2026, 10, 25)  # the clocks go forward at 2, and back at 3
FIRST = {"before": 60, "earliest": "05:30", "others": ""}


def one(h=7, m=0, **more):
    return {"id": "a1", "h": h, "m": m, "days": [], "on": True, "label": "", "first": dict(FIRST), **more}


def on(day, clock):
    return f"{day:%Y%m%d}T{clock.replace(':', '')}00"


class Case(World):
    def setUp(self):
        super().setUp()
        alarm._events.clear()

    def there(self, title, clock, until=None, *more, day=DAY, uid=None):
        more_events(event(uid or f"ev-{title}", title, on(day, clock), on(day, until or f"{min(int(clock[:2]) + 1, 23):02d}:{clock[3:]}"), *more))
        alarm._events.clear()

    def rings(self, a=None, day=DAY, zone=HERE):
        got = alarm.plan(a or one(), day, zone)
        return f"{dt.datetime.fromtimestamp(got['at'], zone):%H:%M}", got


class Time(Case):
    def test_before_the_first_event_and_says_why(self):
        self.there("Ferry", "07:15")
        self.there("Later", "09:00")
        rings, got = self.rings()
        self.assertEqual(rings, "06:15")
        self.assertIn("“Ferry” begins at 07:15", got["why"])

    def test_never_later_than_its_own_time(self):
        self.there("Lunch", "12:00")
        rings, got = self.rings()
        self.assertEqual(rings, "07:00")
        self.assertIn("No event needs you up", got["why"])

    def test_never_earlier_than_you_said(self):
        self.there("Ferry", "06:00")
        rings, got = self.rings()
        self.assertEqual(rings, "05:30")
        self.assertIn("doesn't ring before 05:30", got["why"])

    def test_no_event_is_the_latest_time(self):
        self.assertEqual(self.rings()[0], "07:00")
        self.assertIn("No event", self.rings()[1]["why"])

    def test_one_before_the_earliest_time_is_said_and_doesnt_hide_the_next(self):
        self.there("Night bus", "04:00")
        self.there("Ferry", "07:15")
        rings, got = self.rings()
        self.assertEqual(rings, "06:15")
        self.assertIn("Night bus", got["missed"])

    def test_whole_days_birthdays_cancelled_and_the_day_before_dont_count(self):
        more_events(event("ev-all", "Holiday", f"{DAY:%Y%m%d}", f"{DAY + dt.timedelta(days=1):%Y%m%d}"))
        self.there("Off", "07:00", None, "STATUS:CANCELLED")
        before = DAY - dt.timedelta(days=1)
        more_events(event("ev-night", "Night shift", on(before, "22:00"), on(DAY, "06:30")))
        alarm._events.clear()
        self.assertEqual(self.rings()[0], "07:00")

    def test_the_way_there_counts(self):
        self.there("Ferry", "08:00", None, "X-APPLE-TRAVEL-DURATION:PT30M")
        self.assertEqual(self.rings()[0], "06:30")

    def test_it_repeats(self):
        self.there("Class", "07:30", None, "RRULE:FREQ=WEEKLY")
        self.assertEqual(self.rings(day=DAY + dt.timedelta(days=7))[0], "06:30")


class Others(Case):
    """What somebody else put in your calendar."""
    THEIRS = ("ORGANIZER:mailto:stranger@example.org", "ATTENDEE:mailto:stranger@example.org")

    def test_left_out_unless_you_said_so(self):
        self.there("Meeting", "06:30", None, *self.THEIRS)
        self.assertEqual(self.rings()[0], "07:00")

    def test_only_within_your_limit(self):
        self.there("Meeting", "06:30", None, *self.THEIRS)
        a = one(first={**FIRST, "others": "06:20"})
        self.assertEqual(self.rings(a)[0], "06:20")
        self.there("Meeting 2", "05:45", None, *self.THEIRS)
        self.assertEqual(self.rings(a)[0], "06:20")

    def test_it_can_never_make_it_later_or_silent(self):
        self.there("Ferry", "07:15")
        for title, clock in (("Sleep in", "05:31"), ("Noon", "12:00"), ("Alarm off", "23:30")):
            self.there(title, clock, "23:45", *self.THEIRS, "X-APPLE-TRAVEL-DURATION:PT9999H")
        for others in ("", "06:45", "07:00"):
            with self.subTest(others):
                self.assertEqual(self.rings(one(first={**FIRST, "others": others}))[0], "06:15")

    def test_hostile_words_stay_words(self):
        self.there("</b><img src=x onerror=alert(1)>\\n{at}", "07:15")
        got = self.rings()[1]
        self.assertNotIn("\n", got["why"])
        self.assertIn("<img", got["why"])


class Away(Case):
    def test_no_answer_is_the_latest_time(self):
        for why in (OSError("away"), LookupError("not set up"), ValueError("odd")):
            with self.subTest(why), mock.patch.object(alarm, "calendar_state", side_effect=why):
                rings, got = self.rings()
                self.assertEqual((rings, got["known"]), ("07:00", False))
                self.assertIn("doesn't answer", got["why"])

    def test_what_was_known_in_the_evening_still_holds(self):
        self.there("Ferry", "07:15")
        self.assertEqual(self.rings()[0], "06:15")
        alarm._events.clear()
        with mock.patch.object(alarm, "calendar_state", side_effect=OSError("away")):
            rings, got = self.rings()
            self.assertEqual((rings, got["known"]), ("06:15", False))
            self.assertIn("from before", got["why"])
            self.assertEqual(self.rings(one(8))[0], "08:00", "set otherwise since: what was known isn't about it")

    def test_moved_to_later_it_rings_later_but_never_after_the_latest(self):
        self.there("Ferry", "07:15")
        self.rings()
        file = next(iter((DATA.parent / "storage" / "Calendars").glob("*.ics")))
        file.write_text(file.read_text().replace(on(DAY, "07:15"), on(DAY, "07:45")), newline="")
        from features import caldav
        caldav._caldav.update(key=None)
        alarm._events.clear()
        self.assertEqual(self.rings()[0], "06:45")


class Clocks(Case):
    def test_the_night_the_clocks_go_forward(self):
        """An hour and a half before 04:00 is 01:30 by the clock: 2 to 3 isn't there."""
        self.there("Ferry", "04:00", day=SPRING)
        a = one(3, 30, first={"before": 90, "earliest": "01:00", "others": ""})
        rings, got = self.rings(a, SPRING)
        self.assertEqual(rings, "01:30")
        self.assertEqual(dt.datetime(2026, 3, 29, 4, tzinfo=HERE).timestamp() - got["at"], 90 * 60)

    def test_a_latest_time_the_clocks_skip_is_the_hour_after(self):
        rings, _ = self.rings(one(2, 30, first={"before": 5, "earliest": "01:00", "others": ""}), SPRING)
        self.assertEqual(rings, "03:30")

    def test_the_night_the_clocks_go_back(self):
        """Half past two is there twice: the first one, so it's never late."""
        self.there("Ferry", "04:00", day=AUTUMN)
        rings, got = self.rings(one(3, 45, first={"before": 90, "earliest": "01:00", "others": ""}), AUTUMN)
        self.assertEqual(rings, "02:30")
        self.assertEqual(dt.datetime(2026, 10, 25, 4, tzinfo=HERE).timestamp() - got["at"], 90 * 60)
        rings, got = self.rings(one(2, 30, first={"before": 5, "earliest": "01:00", "others": ""}), AUTUMN)
        self.assertEqual(got["at"], int(dt.datetime(2026, 10, 25, 0, 30, tzinfo=dt.timezone.utc).timestamp()))

    def test_just_after_midnight(self):
        self.there("Night bus", "00:45")
        self.assertEqual(self.rings(one(0, 40, first={"before": 30, "earliest": "00:00", "others": ""}))[0], "00:15")
        self.assertEqual(self.rings(one(0, 40, first={"before": 120, "earliest": "00:10", "others": ""}))[0], "00:10", "never the evening before")

    def test_another_zone(self):
        """An event is a moment: where you are decides what the clock says then, and which day's it is."""
        self.there("Call", "07:00", "08:00")
        west = ZoneInfo("Etc/UTC")  # 05:00 there
        self.assertEqual(self.rings(one(6, 0, first={"before": 30, "earliest": "03:00", "others": ""}), zone=west)[0], "04:30")
        east = ZoneInfo("Etc/GMT-9")
        self.assertEqual(self.rings(one(zone=east), zone=east)[0], "07:00")
        self.assertIn("No event needs you up", self.rings(zone=east)[1]["why"])


class Rules(Case):
    def test_a_rule_that_makes_no_sense_is_no_rule(self):
        for first in (None, [], {"before": "60", "earliest": "05:00"}, {"before": -1, "earliest": "05:00"}, {"before": 60, "earliest": "07:30"}, {"before": 60, "earliest": "5"}, {"before": 60, "earliest": "05:00", "others": "25:00"}, {"before": True, "earliest": "05:00"}):
            with self.subTest(first):
                self.assertIsNone(alarm.rule(one(first=first)))

    def test_others_past_the_latest_time_leaves_them_out(self):
        self.assertEqual(alarm.rule(one(first={**FIRST, "others": "08:00"}))["others"], "")
        self.assertEqual(alarm.rule(one(first={**FIRST, "others": "04:00"}))["others"], "05:30", "the earliest time is the limit for all of them")


class Everybody(Case):
    """The page, the house and the evening's word go by the same time."""

    def setUp(self):
        super().setUp()
        self.there("Ferry", "07:15")
        self.keep(one())

    def keep(self, *alarms):
        write(CLOCK_FILE.name, {"at": 1, "data": {"alarms": list(alarms)}})

    def at(self, clock, day=DAY):
        now = dt.datetime.combine(day, dt.time.fromisoformat(clock), HERE)
        return mock.patch.multiple(alarm, now=lambda: now, zone=lambda: HERE)

    def test_the_house(self):
        moment = lambda clock: dt.datetime.combine(DAY, dt.time.fromisoformat(clock), HERE)
        rule = {"id": "r1", "when": "alarm"}
        self.assertEqual([k[-5:] for k in house.due(rule, moment("06:16"))], ["06:15"])
        self.assertEqual(house.due(rule, moment("07:01")), [], "not again at the latest time")
        self.keep(one(early=int(moment("06:17").timestamp() // 60), lastRang=int(moment("06:17").timestamp() // 60)))
        self.assertEqual([k[-5:] for k in house.due(rule, moment("06:18"))], ["06:15"], "a page that rang two minutes late doesn't make it a second time")
        self.keep({**one(), "first": None})
        self.assertEqual([k[-5:] for k in house.due(rule, moment("07:01"))], ["07:00"])

    def told(self):
        try:
            return [n["title"] + " " + n["body"] for n in json.loads((DATA / "notifications.json").read_text())["items"]]
        except OSError:
            return []

    def test_the_evening_before_says_when_and_why_once(self):
        eve = DAY - dt.timedelta(days=1)
        with self.at("19:59", eve):
            alarm.evening()
        self.assertEqual(self.told(), [])
        with self.at("20:00", eve):
            alarm.evening()
            alarm.evening()
            self.assertEqual(len(self.told()), 1)
            self.assertIn("rings at 06:15 tomorrow", self.told()[0])
            self.assertIn("Ferry", self.told()[0])
            time_watch.opened()  # the same file after a restart
            self.there("Earlier", "06:45")
            alarm.evening()
            alarm.evening()
            self.assertEqual(len(self.told()), 2)
            self.assertIn("now rings at 05:45", self.told()[1])

    def test_it_says_so_when_the_calendar_is_away(self):
        with self.at("21:00", DAY - dt.timedelta(days=1)), mock.patch.object(alarm, "calendar_state", side_effect=OSError("away")):
            alarm.evening()
        self.assertIn("rings at 07:00", self.told()[0])
        self.assertIn("doesn't answer", self.told()[0])

    def test_only_on_its_days_and_while_its_on(self):
        for a in (one(on=False), one(days=[0]), {**one(), "first": None}):
            self.keep(a)
            with self.at("21:00", DAY - dt.timedelta(days=1)):
                alarm.evening()
        self.assertEqual(self.told(), [])

    def test_what_the_page_gets(self):
        with self.at("01:00", DAY):
            status, got = self.get("/api/time/alarms", tz="Europe/Zurich")
        self.assertEqual(status, 200)
        self.assertEqual([(p["id"], p["day"]) for p in got["plans"]], [("a1", "2026-05-13"), ("a1", "2026-05-14")])
        self.assertEqual(got["plans"][0]["latest"] - got["plans"][0]["at"], 45 * 60)

    def test_without_a_calendar_at_all(self):
        from world import STORAGE
        import shutil
        shutil.rmtree(STORAGE / "Calendars")
        from features import caldav
        caldav._caldav.update(key=None)
        alarm._events.clear()
        self.assertEqual(self.rings()[0], "07:00")
