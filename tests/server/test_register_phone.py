"""Calls in the register."""
import json
import unittest
from unittest import mock

from world import DIALLED, HERE, World, Y, P, at, away, calls, card

import register
from features import people
from register import phone

HOSTILE = "x'); DROP TABLE calls;--\n<b>"


class Phone(World):
    def setUp(self):
        super().setUp()
        self.dialled()

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("phone",))
        self.assertEqual(without, {})
        return got["phone"]

    def test_what_a_thing_says(self):
        got = self.ask("between", f"{Y}-05-10", f"{Y}-05-12")
        mira = card("Mira Falk")
        self.assertEqual([(t.key, t.title, t.start, t.who, t.names, t.about) for t in got], [
            (f"{at(f'{Y}-05-10', '09:00')}|+41795550101", "Call with Mira Falk", f"{Y}-05-10T09:00:00+02:00", (mira,), (), "You called"),
            (f"{at(f'{Y}-05-11', '18:00')}|0315550909", "Call with 0315550909", f"{Y}-05-11T18:00:00+02:00", (), ("0315550909",), "You called"),
            ("monica|1", "Call with Mira Falk", f"{Y}-05-12", (mira,), (), "You called")])
        for t in got:
            self.assertEqual(register.get("call", t.key, HERE), t)
        self.assertEqual([register.get("call", k, HERE) for k in ("monica|9", "5|117", "", "x", "9" * 40 + "|1")], [None] * 5)
        self.assertNotIn("boat", json.dumps([t.said() for t in got]))  # what you wrote about it

    def test_one_you_wrote_down_later(self):
        got = register.get("call", f"{at(f'{Y}-05-12', '10:00')}|0795550101", HERE)
        self.assertEqual(got.key, "monica|1")

    def test_finding(self):
        self.assertEqual([t.start[:10] for t in self.ask("find", "mira")], [f"{Y}-05-12", f"{Y}-05-10", f"{P}-12-31"])
        self.assertEqual(len(self.ask("find", "031 555")), 1)

    def test_whose_you_said_it_is(self):
        people.confirm("number", "0315550909", card("Lena Ott"))
        self.assertEqual([t.title for t in self.ask("find", "lena")], ["Call with Lena Ott"])
        people.confirm("number", "0795550101", "")  # nobody's, whatever the address book says
        self.assertEqual(self.ask("between", f"{Y}-05-10", f"{Y}-05-10")[0].who, ())

    def test_hostile_and_away(self):
        calls.keep([{"at": DIALLED[0]["at"] + 5000, "number": "000111222", "name": HOSTILE}])
        away.add("monica")
        got, = self.ask("find", "drop table")
        self.assertEqual((got.title, got.names), (f"Call with {HOSTILE}", (HOSTILE,)))
        with mock.patch.object(phone, "made", side_effect=OSError("away")):
            self.assertEqual(register.find("kayak", HERE, apps=("phone", "trips"))[1], {"phone": "didn't answer"})


if __name__ == "__main__":
    unittest.main()
