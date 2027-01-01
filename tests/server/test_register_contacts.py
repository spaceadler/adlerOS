"""The people in the register."""
import datetime as dt
import time
import unittest
from unittest import mock

from world import HERE, STORAGE, TODAY, World, Y, away, card, carddav, no_address_book

import register
from register import contacts

HOSTILE = "x'\\; DROP TABLE people\\;-- <script>alert(1)</script>"


class Contacts(World):
    def add(self, *people):
        with open(STORAGE / "Contacts" / "people.vcf", "a", newline="") as f:
            for uid, name, more in people:
                f.write(f"BEGIN:VCARD\r\nVERSION:3.0\r\nUID:{uid}\r\nFN:{name}\r\n{more}END:VCARD\r\n")
        carddav._carddav.update(key=None)

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("contacts",))
        self.assertEqual(without, {})
        return got["contacts"]

    def test_what_a_thing_says(self):
        got, = self.ask("find", "mira falk")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.who, got.about, got.start), ("person", card("Mira Falk"), "Mira Falk", {}, (card("Mira Falk"),), "+41 79 555 01 01", ""))
        self.assertEqual(register.get("person", got.key, HERE), got)
        self.assertEqual([register.get("person", k, HERE) for k in ("0" * 16, "1", "../x")], [None] * 3)
        self.assertEqual([t.title for t in self.ask("find", "555 02 02")], ["Jonas Brandt"])
        self.assertEqual([t.title for t in self.ask("find", "lena")], ["Lena Kern", "Lena Ott"])

    def test_monicas_people_without_an_address_book(self):
        no_address_book()
        got, = self.ask("find", "mira")
        self.assertEqual((got.key, got.at, got.who), ("1", {"number": "1"}, ("1",)))
        self.assertEqual(register.get("person", "1", HERE).title, "Mira Falk")
        self.assertEqual(register.between(f"{Y}-01-01", f"{Y}-02-01", HERE, apps=("contacts",)), ({}, {"contacts": "not set up"}))
        away.add("monica")
        self.assertEqual(register.find("kayak", HERE, apps=("contacts", "trips"))[1], {"contacts": "didn't answer"})

    def test_birthdays(self):
        before = TODAY - dt.timedelta(days=3)
        self.add(("b1", "Ada Reed", f"BDAY:1990-{TODAY:%m-%d}\r\nADR:;;Harbour 5;Lucerne;;;\r\n"), ("b2", "Ben Reed", f"BDAY:--{before:%m%d}\r\n"), ("b3", "Ada Reed", f"BDAY:1990-{TODAY:%m-%d}\r\n"), ("b4", "Odd", "BDAY:1990-13-45\r\n"))
        got = self.ask("lately", time.time() - 5 * 86400)
        self.assertEqual([(h.event, h.thing.title, h.thing.start, h.words) for h in got], [("birthday", "Ben Reed", before.isoformat(), "It's Ben Reed's birthday"), ("birthday", "Ada Reed", TODAY.isoformat(), f"It's Ada Reed's birthday, turning {TODAY.year - 1990}")])
        self.assertEqual([h.id for h in got], [h.id for h in self.ask("lately", time.time() - 5 * 86400)])
        self.assertEqual(self.ask("lately", time.time()), [])
        self.assertEqual([t.title for t in self.ask("between", before.isoformat(), TODAY.isoformat())], ["Ben Reed", "Ada Reed"])
        self.assertIn("Harbour 5", got[1].thing.where[0].name)

    def test_the_29th_of_february(self):
        self.add(("leap", "Leap Year", "BDAY:2004-02-29\r\n"))
        self.assertEqual([t.start for t in self.ask("between", "2023-01-01", "2024-12-31")], ["2023-02-28", "2024-02-29"])
        self.assertEqual(self.ask("between", "2001-01-01", "2003-12-31"), [])  # not born yet

    def test_hostile_words_stay_words(self):
        self.add(("bad", HOSTILE, ""))
        got, = self.ask("find", "drop table")
        self.assertEqual(got.title, HOSTILE.replace("\\", ""))

    def test_away(self):
        with mock.patch.object(contacts, "carddav_state", side_effect=OSError("away")):
            self.assertEqual(register.find("kayak", HERE, apps=("contacts",)), ({}, {"contacts": "didn't answer"}))
            with self.assertRaises(OSError):
                register.get("person", "0" * 16, HERE)


if __name__ == "__main__":
    unittest.main()
