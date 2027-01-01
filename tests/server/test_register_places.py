"""Your places in the register, never the ones you hid."""
import unittest

from world import HERE, World, Y, at, places

import register
from register import Place

HOSTILE = "x'); DROP TABLE places;-- <script>alert(1)</script>"


class Places(World):
    def look(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("places",))
        self.assertEqual(without, {})
        return got["places"]

    def test_what_a_thing_says(self):
        got, = self.look("find", "boathouse")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.about, got.where, got.start), ("place", "1", "Boathouse", {}, "Lucerne, Switzerland", (Place("Boathouse", 1, 47.0, 8.3),), ""))
        self.assertEqual(register.get("place", "1", HERE), got)
        self.assertEqual(sorted(t.title for t in self.look("find", "lucerne")), ["Boathouse", "Corner bakery"])
        with places.opened() as db:
            db.execute("UPDATE places SET name = ? WHERE id = 3", (HOSTILE,))
        self.assertEqual([t.title for t in self.look("find", "drop table")], [HOSTILE])

    def test_a_hidden_one_isnt_there(self):
        self.assertEqual(self.look("find", "cellar"), [])
        self.assertEqual([register.get("place", k, HERE) for k in ("2", "99", "", "1 OR 1")], [None] * 4)

    def test_each_time_you_were_there(self):
        got = self.look("between", f"{Y}-05-10", f"{Y}-05-10")
        self.assertEqual([(t.key, t.start, t.end) for t in got], [("1", f"{Y}-05-10T11:00:00+02:00", f"{Y}-05-10T11:30:00+02:00"), ("3", f"{Y}-05-10T13:00:00+02:00", f"{Y}-05-10T13:30:00+02:00")])
        self.assertEqual(self.look("between", f"{Y}-05-11", f"{Y}-05-11"), [])
        with places.opened() as db:
            db.execute("INSERT INTO stays VALUES (?, ?, 1, 0)", (at(f"{Y}-05-20", "22:00"), at(f"{Y}-05-21", "02:00")))
        self.assertEqual([[(t.start[11:16], t.end[11:16]) for t in self.look("between", d, d)] for d in (f"{Y}-05-20", f"{Y}-05-21")], [[("22:00", "00:00")], [("00:00", "02:00")]])

    def test_never_connected(self):
        with places.opened() as db:
            for table in ("places", "spots", "stays", "points"):
                db.execute(f"DELETE FROM {table}")
        for what, args in (("find", ("boat",)), ("between", (f"{Y}-05-10", f"{Y}-05-10"))):
            self.assertEqual(getattr(register, what)(*args, HERE, apps=("places",)), ({}, {"places": "not set up"}))


if __name__ == "__main__":
    unittest.main()
