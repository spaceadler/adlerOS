"""The calendar in the register."""
import datetime as dt
import json
import time
import unittest
from unittest import mock

from world import HERE, STORAGE, SOON, TODAY, World, Y, caldav, card, carddav, event, people, places

import register
from features import links
from register import calendar

HOSTILE = "x'); DROP TABLE events;--<script>alert(1)</script>"


def calendar_of(*events):
    (STORAGE / "Calendars" / "home.ics").write_text("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//tests//\r\n" + "".join(events) + "END:VCALENDAR\r\n", newline="")
    caldav._caldav.update(key=None)


def stamp(at):
    return f"{at:%Y%m%dT%H%M%S}"


class Calendar(World):
    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("calendar",))
        self.assertEqual(without, {})
        return got["calendar"]

    def test_what_a_thing_says(self):
        got, = self.ask("find", "planning")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.start, got.end), ("event", "ev-plan-0001", "Planning", {}, f"{Y}-05-12T09:00:00+02:00", f"{Y}-05-12T10:00:00+02:00"))
        self.assertEqual((got.who, got.names, got.outside), ((card("Jonas Brandt"),), (), True))  # Toni is you
        whole = register.get("event", "ev-born-0001", HERE)
        self.assertEqual((whole.days(), whole.outside), ((f"{Y}-05-14", f"{Y}-05-14"), False))
        self.assertIsNone(register.get("event", "nothing", HERE))

    def test_days_and_their_order(self):
        self.assertEqual([t.key for t in self.ask("between", f"{Y}-05-12", f"{Y}-05-14")], ["ev-plan-0001", "ev-coffee-0001", "ev-born-0001"])
        self.assertEqual([t.key for t in self.ask("find", "lunch")], ["ev-soon-0001", "ev-lunch-0001"])
        self.assertEqual(SOON, self.ask("find", "lunch")[0].start[:10].replace("-", ""))

    def test_a_day_is_yours_and_not_utcs(self):
        calendar_of(event("late", "Late", f"{Y}0510T003000", f"{Y}0510T010000"))
        self.assertEqual(self.ask("between", f"{Y}-05-10", f"{Y}-05-10")[0].days(), (f"{Y}-05-10", f"{Y}-05-10"))

    def test_where(self):
        with places.opened() as db:
            db.execute("UPDATE places SET hidden = 1 WHERE id = 3")
        calendar_of(*(event(f"e{n}", "Row", f"{Y}0510T1{n}0000", f"{Y}0510T1{n}3000", f"LOCATION:{at}") for n, at in enumerate(("boathouse\\, Lucerne", "Harbour 5\\nBern", "Corner bakery", "https://meet.example.org/x", ""))))
        self.assertEqual([[(p.name, p.id) for p in t.where] for t in self.ask("between", f"{Y}-05-10", f"{Y}-05-10")], [[("Boathouse", 1)], [("Harbour 5", None)], [("Corner bakery", None)], [], []])

    def test_birthdays_and_cancelled_ones_arent_there(self):
        folder = STORAGE / "Calendars" / caldav.BIRTHDAYS
        folder.mkdir()
        (folder / "b1.ics").write_text("BEGIN:VCALENDAR\r\n" + event("b1", "Mira's birthday", f"{Y}0510", f"{Y}0511") + "END:VCALENDAR\r\n", newline="")
        calendar_of(event("off", "Off", f"{Y}0510T100000", f"{Y}0510T110000", "STATUS:CANCELLED"), event("on", "On", f"{Y}0510T100000", f"{Y}0510T110000"))
        self.assertEqual([t.key for t in self.ask("between", f"{Y}-05-10", f"{Y}-05-10")], ["on"])

    def test_what_happened(self):
        now = dt.datetime.now(HERE).replace(second=0, microsecond=0)
        calendar_of(event("was", "Was", stamp(now - dt.timedelta(minutes=50)), stamp(now - dt.timedelta(minutes=20))), event("next", "Next", stamp(now + dt.timedelta(minutes=5)), stamp(now + dt.timedelta(minutes=30))),
                    event("far", "Far", stamp(now + dt.timedelta(hours=5)), stamp(now + dt.timedelta(hours=6))))
        got = self.ask("lately", time.time() - 3600)
        self.assertEqual([(h.event, h.thing.key) for h in got if h.event != "soon" or h.thing.key == "next"], [("starts", "was"), ("ends", "was"), ("soon", "next")])
        self.assertEqual([h.id for h in got], [h.id for h in self.ask("lately", time.time() - 3600)])
        self.assertEqual([h.thing.key for h in self.ask("lately", time.time() - 30 * 60)], ["was", "next"])
        self.assertTrue({h.event for h in got} <= set(register.APPS["calendar"].events))

    def test_a_repeating_one_is_one_thing(self):
        first = TODAY - dt.timedelta(days=14)
        calendar_of(event("weekly", "Rowing", f"{first:%Y%m%d}T100000", f"{first:%Y%m%d}T110000", "RRULE:FREQ=WEEKLY"))
        self.assertEqual(len(self.ask("find", "rowing")), 1)
        got = self.ask("lately", time.time() - 8 * 86400)
        self.assertEqual(len({h.id for h in got}), len(got))
        self.assertGreaterEqual(sum(h.event == "ends" for h in got), 1)

    def test_hostile_words_stay_words(self):
        calendar_of(event("bad", HOSTILE, f"{Y}0510T100000", f"{Y}0510T110000", "ATTENDEE:mailto:x@example.org", f"DESCRIPTION:one\\ntwo {HOSTILE}"), event("broken", "No times", "nonsense", "nonsense"))
        got, = self.ask("find", "drop table")
        self.assertEqual((got.title, got.names, got.outside), (HOSTILE, ("x@example.org",), True))
        self.assertNotIn("\n", got.about)
        json.dumps(got.said())

    def test_one_made_from_a_mail_is_outside(self):
        links.link_add({"kind": "mail", "key": "m1|<a@b>", "title": "Hi"}, {"kind": "event", "key": "ev-lunch-0001", "title": "Lunch"})
        self.assertEqual([t.outside for t in self.ask("find", "lunch mira")], [True])

    def test_away(self):
        for wrong, why in ((OSError("away"), "didn't answer"), (LookupError("not set up"), "not set up")):
            with mock.patch.object(calendar, "calendar_state", side_effect=wrong):
                got, without = register.find("kayak", HERE, apps=("calendar", "trips"))
            self.assertEqual((list(got), without), (["trips"], {"calendar": why}))

    def test_contacts_away_leaves_the_events(self):
        with mock.patch.object(carddav, "carddav_state", side_effect=OSError("away")), mock.patch.object(people.company, "carddav_state", side_effect=OSError("away")):
            got, = self.ask("find", "planning")
        self.assertEqual((got.who, got.names), ((), ("jonas@example.org",)))


if __name__ == "__main__":
    unittest.main()
